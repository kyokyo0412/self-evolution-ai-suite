#!/usr/bin/env bash
# deepseek adapter: stable interface over the shared managed lifecycle.
set -euo pipefail

agent_install_project() { suite_agent_install "deepseek" "$1" project "$2"; }
agent_install_global() { suite_agent_install "deepseek" "$1" global "$HOME"; }
agent_uninstall_project() { suite_agent_uninstall "deepseek" project "$1"; }
agent_uninstall_global() { suite_agent_uninstall "deepseek" global "$HOME"; }
