# CLI Anything - Blog System Test Plan

## Test Strategy

### Unit Tests (`test_core.py`)
- Tests for core modules using synthetic data
- No external dependencies (no Flask app, no HTTP)
- Fast execution, isolated testing

### E2E Tests (`test_full_e2e.py`)
- Full pipeline tests with real Flask application
- Tests actual CLI behavior via subprocess
- Validates complete workflows

### Subprocess Tests (`TestCLISubprocess`)
- Tests the installed `cli-anything-blog` command
- Uses `_resolve_cli()` helper to find the executable
- Requires `CLI_ANYTHING_FORCE_INSTALLED=1` for CI

## Unit Test Categories

### Session Module Tests
- `test_session_state_creation` - Create session state
- `test_session_state_is_authenticated` - Check authentication
- `test_session_state_is_admin` - Check admin role
- `test_session_state_token_expiry` - Token expiration logic
- `test_session_save_load` - Save/load persistence
- `test_session_clear` - Clear session

### Project Module Tests
- `test_project_config_creation` - Create project config
- `test_project_config_defaults` - Default values
- `test_project_config_save_load` - Save/load persistence
- `test_find_project_root` - Find project root

### Output Module Tests
- `test_format_article_human` - Article formatting
- `test_format_category_human` - Category formatting
- `test_format_comment_human` - Comment formatting
- `test_format_user_human` - User formatting
- `test_format_success` - Success message
- `test_format_error` - Error message
- `test_cli_result_json` - JSON output

### Client Module Tests (Mocked)
- `test_client_register` - Register user (mocked)
- `test_client_login` - Login user (mocked)
- `test_client_logout` - Logout user (mocked)
- `test_client_article_operations` - Article CRUD (mocked)
- `test_client_category_operations` - Category CRUD (mocked)
- `test_client_comment_operations` - Comment CRUD (mocked)
- `test_client_like_operations` - Like operations (mocked)
- `test_client_favorite_operations` - Favorite operations (mocked)
- `test_client_admin_operations` - Admin operations (mocked)
- `test_client_token_refresh` - Token refresh (mocked)

## E2E Test Scenarios

### User Workflow
1. Register new user
2. Login as user
3. View user info
4. Logout

### Article Workflow
1. Login as admin
2. Create category
3. Publish article
4. Edit article
5. View article detail
6. Delete article
7. Logout

### Comment Workflow
1. Login as user
2. List articles
3. Publish comment
4. List comments
5. Delete comment
6. Logout

### Admin Workflow
1. Login as admin
2. View dashboard
3. List users
4. Disable user
5. Review pending comments
6. Manage sensitive words
7. Logout

### Like/Favorite Workflow
1. Login as user
2. Toggle like on article
3. Check like status
4. Toggle favorite
5. Check favorite status
6. View favorites
7. Logout

## Test Results

### Unit Tests (test_core.py) - 2026-04-08

**Result: 36 passed in 0.27s**

```
============================= test session starts =============================
platform win32 -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0

cli_anything/blog/tests/test_core.py::TestSessionState::test_session_state_creation PASSED
cli_anything/blog/tests/test_core.py::TestSessionState::test_session_state_defaults PASSED
cli_anything/blog/tests/test_core.py::TestSessionState::test_is_authenticated PASSED
cli_anything/blog/tests/test_core.py::TestSessionState::test_is_admin PASSED
cli_anything/blog/tests/test_core.py::TestSessionState::test_token_expiry PASSED
cli_anything/blog/tests/test_core.py::TestSessionState::test_to_dict_and_from_dict PASSED
cli_anything/blog/tests/test_core.py::TestSessionPersistence::test_save_and_load_session PASSED
cli_anything/blog/tests/test_core.py::TestSessionPersistence::test_clear_session PASSED
cli_anything/blog/tests/test_core.py::TestSessionPersistence::test_load_nonexistent_session PASSED
cli_anything/blog/tests/test_core.py::TestProjectConfig::test_project_config_creation PASSED
cli_anything/blog/tests/test_core.py::TestProjectConfig::test_project_config_defaults PASSED
cli_anything/blog/tests/test_core.py::TestProjectConfig::test_project_config_serialization PASSED
cli_anything/blog/tests/test_core.py::TestProjectPersistence::test_save_and_load_project_config PASSED
cli_anything/blog/tests/test_core.py::TestProjectPersistence::test_find_project_root_with_pyproject PASSED
cli_anything/blog/tests/test_core.py::TestProjectPersistence::test_find_project_root_with_run_py PASSED
cli_anything/blog/tests/test_core.py::TestProjectPersistence::test_find_project_root_not_found PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_article_human PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_category_human PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_comment_human PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_user_human PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_datetime PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_pagination_human PASSED
cli_anything/blog/tests/test_core.py::TestOutputFormatting::test_format_like_status PASSED
cli_anything/blog/tests/test_core.py::TestCLIResult::test_success_result_to_json PASSED
cli_anything/blog/tests/test_core.py::TestCLIResult::test_error_result_to_json PASSED
cli_anything/blog/tests/test_core.py::TestFormatMessages::test_format_success_human PASSED
cli_anything/blog/tests/test_core.py::TestFormatMessages::test_format_success_json PASSED
cli_anything/blog/tests/test_core.py::TestFormatMessages::test_format_error_human PASSED
cli_anything/blog/tests/test_core.py::TestFormatMessages::test_format_error_json PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_creation PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_register_success PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_login_success PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_list_articles PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_error_handling PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_session_state PASSED
cli_anything/blog/tests/test_core.py::TestBlogClient::test_client_is_authenticated PASSED

============================= 36 passed in 0.27s ==============================
```

### E2E Tests (test_full_e2e.py)

E2E tests require the Flask application to be running. Run with:
```bash
# Start Flask app first
cd /path/to/blog-system && python run.py

# Then run E2E tests
pytest test_full_e2e.py -v
```

For CI with installed CLI:
```bash
CLI_ANYTHING_FORCE_INSTALLED=1 pytest test_full_e2e.py -v
```

---

## Running Tests

```bash
# Unit tests only
pytest test_core.py -v

# E2E tests (requires Flask app running)
pytest test_full_e2e.py -v

# All tests
pytest -v --tb=short

# With coverage
pytest --cov=cli_anything.blog --cov-report=term-missing
```