/* ESP-IDF RTOS core only. No network/flash calls on bare APP CPU. */
#include "../core/net.h"
#include "esp_attr.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "nvs.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/event_groups.h"
#include "lwip/sockets.h"
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include <errno.h>
#include "sdkconfig.h"
#if !defined(CONFIG_ESP_COEX_SW_COEXIST_ENABLE) || !CONFIG_ESP_COEX_SW_COEXIST_ENABLE
#error "Wi-Fi experiment requires software radio coexistence"
#endif
DRAM_ATTR net_mail synapse_net;
static EventGroupHandle_t events;
#define EV_IP 1u
static nvs_handle_t store;
static int persist(void *unused,const net_config *cfg) {
    (void)unused;
    esp_err_t e=cfg?nvs_set_blob(store,"station",cfg,sizeof(*cfg)):nvs_erase_key(store,"station");
    if(!cfg&&e==ESP_ERR_NVS_NOT_FOUND)e=ESP_OK;
    return e==ESP_OK&&nvs_commit(store)==ESP_OK;
}
static void on_event(void *arg,esp_event_base_t base,int32_t id,void *data) {
    (void)arg;(void)data;
    if(base==IP_EVENT&&id==IP_EVENT_STA_GOT_IP)xEventGroupSetBits(events,EV_IP);
    if((base==WIFI_EVENT&&id==WIFI_EVENT_STA_DISCONNECTED)||(base==IP_EVENT&&id==IP_EVENT_STA_LOST_IP))xEventGroupClearBits(events,EV_IP);
}
static int start_station(const net_config *c) {
    wifi_init_config_t init=WIFI_INIT_CONFIG_DEFAULT();
    if(esp_netif_init()!=ESP_OK)return 0;
    esp_err_t e=esp_event_loop_create_default();if(e!=ESP_OK&&e!=ESP_ERR_INVALID_STATE)return 0;
    if(!esp_netif_create_default_wifi_sta()||esp_wifi_init(&init)!=ESP_OK)return 0;
    if(esp_event_handler_register(WIFI_EVENT,ESP_EVENT_ANY_ID,on_event,0)!=ESP_OK||
       esp_event_handler_register(IP_EVENT,ESP_EVENT_ANY_ID,on_event,0)!=ESP_OK)return 0;
    wifi_config_t w={0};memcpy(w.sta.ssid,c->bytes,c->ssid_len);memcpy(w.sta.password,c->bytes+c->ssid_len,c->psk_len);
    w.sta.threshold.authmode=c->psk_len?WIFI_AUTH_WPA2_PSK:WIFI_AUTH_OPEN;
    int ok=esp_wifi_set_storage(WIFI_STORAGE_RAM)==ESP_OK&&esp_wifi_set_mode(WIFI_MODE_STA)==ESP_OK&&esp_wifi_set_config(WIFI_IF_STA,&w)==ESP_OK&&esp_wifi_start()==ESP_OK;
    net_wipe(&w,sizeof(w));return ok;
}
static int open_discovery(void) {
    int fd=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);if(fd<0)return -1;
    struct sockaddr_in a={0};a.sin_family=AF_INET;a.sin_port=htons(NET_PORT);a.sin_addr.s_addr=htonl(INADDR_ANY);
    if(fcntl(fd,F_SETFL,O_NONBLOCK)<0||bind(fd,(struct sockaddr *)&a,sizeof(a))<0){close(fd);return -1;}return fd;
}
static void network_task(void *arg) {
    uint8_t flags=NET_READY|((uintptr_t)arg?NET_BT_INIT:0),result=NET_NONE;net_stage stage={0};net_config cfg={0};
    int fd=-1,station=0,storage=0;uint32_t last_connect=0,last_reply=0,last_bind=0;
    storage=nvs_open("synapse",NVS_READWRITE,&store)==ESP_OK;
    events=xEventGroupCreate();
    if(!storage||!events)flags|=NET_ERROR;
    if(storage){size_t n=sizeof(cfg);esp_err_t e=nvs_get_blob(store,"station",&cfg,&n);
        if(e==ESP_OK&&n==sizeof(cfg)&&net_valid(&cfg)){flags|=NET_CONFIG;if(events)station=start_station(&cfg);if(!station)flags|=NET_ERROR;}
        else if(e!=ESP_ERR_NVS_NOT_FOUND)flags|=NET_ERROR;
    }
    net_wipe(&cfg,sizeof(cfg));
    if(station){esp_wifi_connect();last_connect=(uint32_t)(xTaskGetTickCount()*portTICK_PERIOD_MS);}
    for(;;){
        uint32_t now=(uint32_t)(xTaskGetTickCount()*portTICK_PERIOD_MS);
        if(stage.active&&now-stage.last>=30000u){net_wipe(&stage,sizeof(stage));result=NET_EXPIRED;}
        if(station&&(xEventGroupGetBits(events)&EV_IP))flags|=NET_IP;else flags&=(uint8_t)~NET_IP;
        if(station&&!(flags&NET_IP)&&now-last_connect>=10000u){last_connect=now;esp_wifi_connect();}
        if(!(flags&NET_IP)&&fd>=0){close(fd);fd=-1;}
        if((flags&NET_IP)&&fd<0&&now-last_bind>=1000u){last_bind=now;fd=open_discovery();}
        if(fd>=0){flags|=NET_DISCOVERY;uint8_t buf[32];struct sockaddr_in peer;socklen_t len=sizeof(peer);
            int n=recvfrom(fd,buf,sizeof(buf),0,(struct sockaddr *)&peer,&len);
            if(n>=0&&net_discover(buf,(size_t)n)&&now-last_reply>=250u){last_reply=now;(void)sendto(fd,NET_REPLY,sizeof(NET_REPLY)-1,0,(struct sockaddr *)&peer,len);}
        }else flags&=(uint8_t)~NET_DISCOVERY;
        net_msg q;
        if(net_take(&synapse_net,&q)){
            result=storage?net_apply(&stage,&q,now,persist,0):NET_STORAGE;
            if(result==NET_ACCEPTED&&(q.op==NET_COMMIT||q.op==NET_CLEAR))flags|=NET_REBOOT;
            net_wipe(&q,sizeof(q));net_finish(&synapse_net,(uint32_t)flags|((uint32_t)result<<8));
        }else net_store(&synapse_net.status,(uint32_t)flags|((uint32_t)result<<8));
        vTaskDelay(pdMS_TO_TICKS(20)?pdMS_TO_TICKS(20):1);
    }
}
void synapse_net_start(int bt_initialized) {
    if(xTaskCreatePinnedToCore(network_task,"synapse_net",4096,(void *)(uintptr_t)!!bt_initialized,4,0,0)!=pdPASS)net_store(&synapse_net.status,NET_ERROR);
}
