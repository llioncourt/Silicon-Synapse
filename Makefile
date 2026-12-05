.PHONY: test clean test-net
CC ?= cc
CFLAGS ?= -std=c11 -Wall -Wextra -Werror -g
SANITIZERS ?= -fsanitize=address,undefined
TESTS = test test_md test_host test_sega test_sega_overlay
# Explicitly local, no workflows.
test:
	@set -e; for t in $(TESTS); do $(CC) $(CFLAGS) -Itests/stubs $(SANITIZERS) tests/$$t.c -o synapse-test; ./synapse-test; done
test-net:
	$(CC) $(CFLAGS) $(SANITIZERS) -pthread tests/test_net.c -o synapse-test
	./synapse-test
	$(CC) $(CFLAGS) $(SANITIZERS) tests/test_discovery.c -o synapse-test
	./synapse-test
clean:
	rm -f synapse-test
