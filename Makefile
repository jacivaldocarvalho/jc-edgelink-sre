.DEFAULT_GOAL := help

PYTHON ?= python3

.PHONY: help ci preflight lab-up lab-status lab-test lab-down

help:
	@printf '%s\n' \
	  'make ci          Run static repository validation' \
	  'make preflight   Inspect host, local images, address pools and risk expiry' \
	  'make lab-up      Authorized owner: start the protected local lab' \
	  'make lab-status  Authorized owner: inspect topology and effective controls' \
	  'make lab-test    Authorized owner: check direct links and isolation without OSPF' \
	  'make lab-down    Authorized owner: verified D07 teardown and reconciliation' \
	  'See lab/README.md for protected provisioning and failure recovery.'

ci:
	@"$(PYTHON)" -B scripts/check_ci.py

preflight:
	@if [ -n "$$FRR_ARCHIVE" ]; then \
	    /usr/bin/python3 -BE lab/lifecycle/preflight.py --archive "$$FRR_ARCHIVE"; \
	  else \
	    /usr/bin/python3 -BE lab/lifecycle/preflight.py; \
	  fi

lab-up lab-status lab-test lab-down:
	@test -t 0 || { printf '%s\n' 'Use the Project Owner interactive terminal.' >&2; exit 1; }
	@/usr/bin/sudo -k -- /usr/bin/python3 -IB /usr/local/lib/jc-edgelink-sre/lifecycle.py $@
