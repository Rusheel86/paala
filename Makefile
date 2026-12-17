.PHONY: local backtest test demo-seed deploy destroy
local backtest test demo-seed deploy destroy:
	uv run python tasks.py $@
