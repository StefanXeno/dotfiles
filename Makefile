# Dev shortcuts for this repo. Tools (pre-commit, gitleaks, shellcheck, shfmt) come from mise.
SHELL_FILES := install.sh ai/sync ai/link-skills $(wildcard test/*.sh) zsh/bin/notify-send shell-ai/bin/ai-chooser shell-ai/bin/ai shell-ai/bin/ai-lib.sh $(wildcard shell-ai/bin/ai-providers/*.sh) zsh/bin/wt-settings zsh/bin/claude-usage zsh/bin/claude-automode zsh/bin/tmux-ai-status zsh/bin/hypr-nav zsh/bin/hyprpm-sync zsh/bin/hypr-look zsh/bin/hypr-power zsh/bin/hypr-clipboard zsh/bin/hypr-nightlight zsh/bin/hypr-autolock zsh/bin/hypr-apps zsh/bin/hypr-shot zsh/bin/hyprlock-media zsh/bin/spotify-start zsh/bin/waybar-shows
STOW_PACKAGES := $(shell sed -n 's/^STOW_PACKAGES=(\(.*\))/\1/p' install.sh)
# Desktop packages only where Hyprland is installed (same rule as install.sh)
STOW_PACKAGES += $(if $(shell command -v Hyprland),$(shell sed -n 's/^DESKTOP_STOW_PACKAGES=(\(.*\))/\1/p' install.sh))

.DEFAULT_GOAL := help
.PHONY: help hooks lint fmt secrets stow rules rules-check test

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

hooks: ## Install the git hooks (pre-commit + pre-push)
	pre-commit install

lint: ## Run all hooks (shellcheck, shfmt, gitleaks) on every file
	pre-commit run --all-files

fmt: ## Format shell scripts with shfmt (options: .editorconfig)
	shfmt -w $(SHELL_FILES)

secrets: ## Scan the full git history and the working tree for secrets
	gitleaks git --redact --no-banner .
	gitleaks dir --redact --no-banner .

stow: ## Re-stow all packages listed in install.sh
	@find "$$HOME/bin" "$$HOME/.zsh" -maxdepth 1 -xtype l -lname "*$(notdir $(CURDIR))/*" -delete 2>/dev/null || true
	@for p in $(STOW_PACKAGES); do echo "stow $$p"; stow --no-folding -d "$(CURDIR)" -t "$$HOME" "$$p"; done
	@ai/link-skills

rules: ## Regenerate the Claude / opencode rules from ai/
	ai/sync

rules-check: ## Fail if the generated rules are out of date
	ai/sync --check

test: ## Docker end-to-end install test
	./test/run.sh install
