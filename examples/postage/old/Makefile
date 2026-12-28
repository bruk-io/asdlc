all: bin/postage bin/takings

bin/%: %.cbl
	mkdir -p bin
	cobc -x -o $@ $<
