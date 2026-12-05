.PHONY: test clean
CC ?= cc
CFLAGS ?= -std=c11 -Wall -Wextra -Werror -g
SANITIZERS ?= -fsanitize=address,undefined
test:
	$(CC) $(CFLAGS) $(SANITIZERS) tests/test.c -o synapse-test
	./synapse-test
clean:
	rm -f synapse-test
