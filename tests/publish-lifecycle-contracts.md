# Publish and Enable/Disable Lifecycle Contracts

## 1. Publish Packaging Contract
1. **Target Artifact**: Execution of `ai-suite publish` outputs `ai-suite-package.tar.gz`.
2. **Layer Preservation**: The archive must contain all 4 architectural layers:
   - `layer1-abstraction`
   - `layer2-cognitive`
   - `layer3-registry`
   - `layer4-evolutionary`
3. **Domain Sanitization**:
   - `layer3-registry/domains` must NOT be present in the package.
   - Reject restricted company and product names in file contents and archive paths.
   - Include the declared offline test suite and dependencies.
4. **Self-Sufficiency**: The packaged suite must be executable and capable of installing agents independently.

## 2. Enable (Install) Contract
1. **Multi-Agent Coverage**: Must support `--agent cursor|claude|opencode|continue|roo-code|codex|all`.
2. **Project Scope Isolation**:
   - Installs to target project directory.
   - Forbids project-scoped installation within the AI suite development repo itself.
3. **Artifact Integrity**:
   - Deploys all required rules, skills, templates, scripts, directives, and agent entrypoints.
   - For Cursor: Deploys `.mdc` rules without duplicate raw `.md` files.

## 3. Disable (Uninstall) Contract
1. **Symmetric Cleanliness**: Every file and directory created by `enable` must be removed by `disable`.
2. **Block De-registration**: Sentinel blocks must be cleanly stripped from configuration files.
3. **Zero Leftovers**: Must leave zero stray temporary files or empty agent directories.
