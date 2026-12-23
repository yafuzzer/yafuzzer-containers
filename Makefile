.PHONY: all
all:
	CGO_ENABLED=0 go build -trimpath -o /out/control control.go
