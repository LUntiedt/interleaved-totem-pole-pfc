# PC test of the control algorithm (gcc or clang), no TI tools needed.
test:
	mkdir -p build
	cc -O1 -Wall -Isrc -o build/test_control test/test_control.c src/control.c -lm
	./build/test_control

clean:
	rm -rf build

.PHONY: test clean
