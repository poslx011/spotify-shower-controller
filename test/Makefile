CXX      ?= c++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -O2

.PHONY: all test clean

all: test_core

test_core: test_core.cpp core.h
	$(CXX) $(CXXFLAGS) test_core.cpp -o test_core

test: test_core
	./test_core

clean:
	rm -f test_core
