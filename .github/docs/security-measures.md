# Security Measures for Auto-Rebase Workflow

This document describes the security measures implemented in the auto-rebase workflow to protect against common security vulnerabilities and ensure safe operation.

## Overview

The auto-rebase workflow implements multiple layers of security to protect against:
- Command injection attacks
- Unauthorized access
- Privilege escalation
- Malicious input
- Token permission issues

## Security Measures

### 1. GITHUB_TOKEN Permission Validation

**Requirement:** 4.3 - Verify GITHUB_TOKEN has required permissions

**Implementation:**
- Validates token permissions at workflow start
- Checks for `contents: write` permission (required for git push)
- Checks for `pull-requests: write` permission (required for comments and labels)
- Fails fast if permissions are insufficient

**Location:** 
- `.github/workflows/auto-rebase.yml` - "Validate security and permissions" step
- `.github/scripts/security-validation.sh` - `validate_token_permissions()` function

**Example:**
```yaml
- name: Validate security and permissions
  env:
    GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
  run: |
    echo "🔒 Performing security validation..."
    if .github/scripts/security-validation.sh validate-token; then
      echo "✅ Security validation passed"
    else
      echo "❌ Security validation failed"
      exit 1
    fi
```

### 2. Command Injection Protection

**Requirement:** 4.3 - Prevent command injection through user input

**Implementation:**
- All user inputs are sanitized before use in shell commands
- Special characters are escaped using `printf '%q'`
- Input validation based on expected format (PR numbers, branch names, usernames)
- Dangerous characters are removed or escaped

**Protected Inputs:**
- PR numbers (must be numeric only)
- Branch names (alphanumeric, dash, underscore, slash, dot only)
- Usernames (GitHub username format)
- Comment text (dangerous characters removed)

**Location:**
- `.github/scripts/security-validation.sh` - `sanitize_input()` function

**Example:**
```bash
# Sanitize PR number (only digits allowed)
PR_NUMBER=$(sanitize_input "$PR_NUMBER" "pr_number")

# Sanitize branch name (safe characters only)
BRANCH_NAME=$(sanitize_input "$BRANCH_NAME" "branch_name")

# Sanitize username
USERNAME=$(sanitize_input "$USERNAME" "username")
```

**Validation Rules:**

| Input Type | Allowed Characters | Additional Checks |
|------------|-------------------|-------------------|
| `pr_number` | `0-9` | Must be numeric |
| `branch_name` | `a-zA-Z0-9/_.-` | No `..`, no absolute paths, no `refs/` |
| `username` | `a-zA-Z0-9[]_-` | GitHub username format |
| `comment` | Escaped | Backticks, `$`, `\`, `!` removed |

### 3. PR Author Identity Verification

**Requirement:** 4.3 - Verify PR author is authorized for auto-rebase

**Implementation:**
- Verifies PR author against allowed list before rebase
- Default allowed authors: `dependabot[bot]`, `github-actions[bot]`
- Configurable through `.github/auto-rebase-config.yml`
- Prevents unauthorized PRs from being auto-rebased

**Location:**
- `.github/scripts/security-validation.sh` - `verify_pr_author()` function
- `.github/scripts/filter-prs.sh` - `is_allowed_author()` function
- `.github/workflows/auto-rebase.yml` - "Determine PR to process" step

**Example:**
```bash
# Verify PR author
if verify_pr_author "$PR_NUMBER"; then
  echo "✅ PR author verified"
else
  echo "❌ PR author not in allowed list"
  exit 1
fi
```

**Configuration:**
```yaml
# .github/auto-rebase-config.yml
filters:
  allowed_authors:
    - dependabot[bot]
    - github-actions[bot]
    - renovate[bot]
```

### 4. Commenter Permission Verification

**Requirement:** 4.3 - Verify users triggering manual rebase have appropriate permissions

**Implementation:**
- Validates commenter permissions when `/rebase` command is used
- Requires `write` or `admin` permission level
- Uses GitHub API to check collaborator permissions
- Denies access with informative message if insufficient permissions

**Location:**
- `.github/scripts/security-validation.sh` - `verify_commenter_permissions()` function
- `.github/workflows/auto-rebase.yml` - "Determine PR to process" step

**Example:**
```bash
# Verify commenter has write permission
if verify_commenter_permissions "$COMMENTER" "write"; then
  echo "✅ Commenter has required permissions"
else
  echo "❌ Insufficient permissions"
  exit 1
fi
```

**Permission Levels:**
- `admin` - Full repository access
- `write` - Can push to repository (required for `/rebase`)
- `read` - Read-only access (insufficient)
- `none` - No access (insufficient)

### 5. Safe Force Push with --force-with-lease

**Requirement:** 4.3 - Use safe force push to prevent data loss

**Implementation:**
- Uses `--force-with-lease` instead of `--force` for push operations
- Prevents overwriting commits if remote has been updated
- Configurable through workflow configuration
- Provides additional safety against race conditions

**Location:**
- `.github/scripts/rebase-pr.sh` - `rebase_pr()` function

**Example:**
```bash
# Safe force push
if [[ "$USE_FORCE_WITH_LEASE" == "true" ]]; then
    git push --force-with-lease origin "pr-$pr_num:$head_branch"
else
    git push --force origin "pr-$pr_num:$head_branch"
fi
```

**Benefits:**
- Prevents accidental overwrite of new commits
- Fails if remote branch has been updated since fetch
- Safer than `--force` in concurrent scenarios

### 6. Branch Name Validation

**Requirement:** 4.3 - Prevent path traversal and malicious branch names

**Implementation:**
- Validates branch names before use in git commands
- Prevents path traversal attacks (`..`)
- Prevents absolute paths (`/`)
- Prevents dangerous ref names (`refs/`)
- Only allows safe characters

**Location:**
- `.github/scripts/security-validation.sh` - `validate_branch_name()` function
- `.github/workflows/auto-rebase.yml` - "Execute rebase for eligible PRs" step

**Example:**
```bash
# Validate branch name
if validate_branch_name "$BRANCH_NAME"; then
  echo "✅ Branch name is safe"
else
  echo "❌ Invalid branch name"
  exit 1
fi
```

**Blocked Patterns:**
- `../../../etc/passwd` (path traversal)
- `/etc/passwd` (absolute path)
- `refs/heads/main` (direct ref manipulation)

## Security Workflow

```mermaid
graph TD
    A[Workflow Triggered] --> B[Validate Token Permissions]
    B --> C{Permissions OK?}
    C -->|No| D[Fail Workflow]
    C -->|Yes| E[Sanitize Inputs]
    E --> F[Validate PR Number]
    F --> G[Validate Branch Names]
    G --> H{Manual Trigger?}
    H -->|Yes| I[Verify Commenter Permissions]
    H -->|No| J[Verify PR Author]
    I --> K{Authorized?}
    J --> K
    K -->|No| L[Skip/Deny]
    K -->|Yes| M[Execute Rebase]
    M --> N[Use --force-with-lease]
    N --> O[Complete]
```

## Security Best Practices

### For Workflow Maintainers

1. **Never disable security checks** - All validation steps are critical
2. **Review allowed authors list** - Keep it minimal and specific
3. **Monitor workflow logs** - Check for security warnings
4. **Update dependencies** - Keep GitHub Actions up to date
5. **Audit permissions** - Regularly review token permissions

### For Repository Administrators

1. **Enable branch protection** - Protect main branches
2. **Require status checks** - Ensure CI passes before merge
3. **Limit workflow permissions** - Use least privilege principle
4. **Review workflow changes** - Audit changes to workflow files
5. **Monitor security alerts** - Enable Dependabot security updates

### For Contributors

1. **Don't bypass security** - Never try to circumvent checks
2. **Report issues** - Report security concerns immediately
3. **Use `/rebase` carefully** - Only trigger when necessary
4. **Verify PR source** - Check PR author before approving

## Security Testing

### Manual Testing

Test security measures manually:

```bash
# Test input sanitization
.github/scripts/security-validation.sh sanitize "123" pr_number
.github/scripts/security-validation.sh sanitize "feature/test" branch_name

# Test token validation
.github/scripts/security-validation.sh validate-token

# Test author verification
.github/scripts/security-validation.sh verify-author 123

# Test commenter permissions
.github/scripts/security-validation.sh verify-commenter "octocat" write

# Test branch validation
.github/scripts/security-validation.sh validate-branch "main"
```

### Automated Testing

Security tests are included in the test suite:

```bash
# Run security validation tests
.github/scripts/test-security-validation.sh
```

## Incident Response

If a security issue is discovered:

1. **Disable the workflow** - Immediately disable auto-rebase
2. **Assess impact** - Determine what was affected
3. **Fix the issue** - Implement and test the fix
4. **Review logs** - Check for any exploitation
5. **Re-enable carefully** - Test thoroughly before re-enabling

## Security Checklist

Before enabling auto-rebase:

- [ ] GITHUB_TOKEN has `contents: write` permission
- [ ] GITHUB_TOKEN has `pull-requests: write` permission
- [ ] Allowed authors list is configured
- [ ] Branch protection rules are enabled
- [ ] Security validation step is present in workflow
- [ ] Input sanitization is enabled
- [ ] `--force-with-lease` is configured
- [ ] Commenter permission checks are enabled
- [ ] Security documentation is reviewed

## References

- [GitHub Actions Security Best Practices](https://docs.github.com/en/actions/security-guides/security-hardening-for-github-actions)
- [Git Security](https://git-scm.com/book/en/v2/Git-Tools-Credential-Storage)
- [OWASP Command Injection](https://owasp.org/www-community/attacks/Command_Injection)
- [GitHub Token Permissions](https://docs.github.com/en/actions/security-guides/automatic-token-authentication)

## Contact

For security concerns, please contact the repository maintainers or open a security advisory.
