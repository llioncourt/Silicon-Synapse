#include "../core/net.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
int main(void){int srv=socket(AF_INET,SOCK_DGRAM,0),cli=socket(AF_INET,SOCK_DGRAM,0);assert(srv>=0&&cli>=0);
    struct sockaddr_in addr={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};socklen_t len=sizeof(addr);assert(!bind(srv,(void*)&addr,len)&&!getsockname(srv,(void*)&addr,&len));
    assert(sendto(cli,NET_QUERY,8,0,(void*)&addr,len)==8);uint8_t buf[64];struct sockaddr_in peer;socklen_t pn=sizeof(peer);
    ssize_t n=recvfrom(srv,buf,sizeof(buf),0,(void*)&peer,&pn);assert(n==8&&net_discover(buf,n));
    assert(sendto(srv,NET_REPLY,sizeof(NET_REPLY)-1,0,(void*)&peer,pn)==sizeof(NET_REPLY)-1);n=recv(cli,buf,sizeof(buf),0);assert(n==sizeof(NET_REPLY)-1&&!memcmp(buf,NET_REPLY,n));
    assert(sendto(cli,"SYNAPSE!",8,0,(void*)&addr,len)==8);n=recv(srv,buf,sizeof(buf),0);assert(n==8&&!net_discover(buf,n));close(srv);close(cli);puts("PASS: real loopback UDP query/reply and invalid-query rejection");return 0;}
