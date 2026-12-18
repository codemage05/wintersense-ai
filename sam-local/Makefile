# SAM invokes this target from a scratch copy of the template directory.
# Expand the existing Linux package intact, including pydantic_core's .so.
WINTERSENSE_ROOT ?= $(abspath $(dir $(firstword $(MAKEFILE_LIST)))/..)
.PHONY: build-Planner
build-Planner:
	python3 -m zipfile -e "$(WINTERSENSE_ROOT)/.aws-sam/planner.zip" "$(ARTIFACTS_DIR)"
	cp sam_entry.py "$(ARTIFACTS_DIR)/sam_entry.py"
