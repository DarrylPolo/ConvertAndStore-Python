# Convert and Store Python SDK

Official Python SDK for the [Convert and Store API](https://convertandstore.com/api-docs).

Use this SDK to:

- authenticate with API keys or desktop session tokens
- list tools and inspect tool metadata
- run file-based conversions across the live tool library
- run URL-based tools like website screenshots
- upload, replace, move, share, encrypt, decrypt, download, and batch rename files
- create and manage folders
- work with shared folders
- manage watch folders, team settings, invitations, team watch folders, and webhooks
- update account vault settings

## Install

```bash
pip install git+https://github.com/DarrylPolo/ConvertAndStore-Python.git
```

For local development:

```bash
pip install -e .
```

## Quick start

```python
from convertandstore import ConvertAndStoreClient

client = ConvertAndStoreClient(api_key="your-api-key")

me = client.get_me()
tools = client.list_tools()

print(me["plan_code"])
print(len(tools))
```

## Desktop login flow

```python
from convertandstore import ConvertAndStoreClient

client = ConvertAndStoreClient()
session = client.login_with_password(
    email="admin@convertandstore.com",
    password="your-password",
    device_name="Python integration",
)

print(session["token"])
print(session["user"]["email"])
```

## Examples

### Convert an image

```python
result = client.convert_tool("jpg-to-png", "./photo.jpg")
print(result["download_url"])
```

### Create an archive from many files

```python
archive = client.convert_tool_many(
    "zip-create",
    ["./docs/quote.pdf", "./docs/image.png", "./docs/data.csv"],
    {"archive_name": "project-delivery"},
)

print(archive["download_url"])
```

### Take a website screenshot

```python
screenshot = client.take_website_screenshot(
    "https://example.com",
    {
        "viewport_width": 1440,
        "viewport_height": 1024,
        "delay_ms": 1200,
    },
)

print(screenshot["preview_url"])
```

### Upload into a folder

```python
uploaded = client.upload_file(
    "./deliverables/final.pdf",
    folder_id=42,
    title="Final proposal",
    description="Client-ready version",
)
```

## Main methods

### Public methods

- `get_status()`
- `list_tools()`
- `get_tool(slug)`

### Auth and account

- `login_with_password(email, password, device_name="Python SDK", persist_token=True)`
- `logout_desktop()`
- `get_me()`
- `set_api_key(api_key)`
- `set_bearer_token(token)`
- `clear_token()`
- `update_vault_settings(vault_enabled=None, auto_encrypt_uploads=None)`

### Files

- `list_files(filters=None)`
- `get_file(file_id)`
- `upload_file(upload, folder_id=None, title=None, description=None)`
- `replace_file(file_id, upload, title=None, description=None)`
- `encrypt_file(file_id)`
- `decrypt_file(file_id)`
- `share_file(file_id, is_public=True)`
- `delete_file(file_id)`
- `move_file(file_id, folder_id=None)`
- `batch_rename_files(file_ids, sequence_type="numeric", prefix="", suffix="", start_at=1, padding=0)`
- `download_file(file_id)`
- `save_file_download(file_id, destination_path)`

### Folders and sharing

- `list_folders()`
- `create_folder(name)`
- `delete_folder(folder_id, mode="root", target_folder_id=None)`
- `list_shared_folders()`
- `get_shared_folder(share_id)`
- `download_shared_folder_file(share_id, file_id)`
- `save_shared_folder_file_download(share_id, file_id, destination_path)`
- `share_folder_with_member(folder_id, member_identifier)`
- `revoke_folder_member_share(folder_id, share_id)`

### Watch folders and sync

- `get_watch_folders()`
- `create_watch_folder(attributes)`
- `update_watch_folder(rule_id, attributes)`
- `delete_watch_folder(rule_id)`
- `get_sync_manifest()`

### Team

- `get_team()`
- `update_team(attributes)`
- `invite_team_member(email, role="member")`
- `revoke_team_invitation(invitation_id)`
- `update_team_member_role(membership_id, role)`
- `remove_team_member(membership_id)`
- `create_team_watch_folder(attributes)`
- `update_team_watch_folder(rule_id, attributes)`
- `delete_team_watch_folder(rule_id)`

### Webhooks

- `get_webhooks()`
- `create_webhook(name, endpoint_url, events)`
- `delete_webhook(endpoint_id)`

### Tool conversions

- `convert_tool(slug, upload, options=None)`
- `convert_tool_many(slug, uploads, options=None)`
- `convert_tool_from_url(slug, url, options=None)`
- `take_website_screenshot(url, options=None)`

## Tool coverage

The SDK works against the live generic conversion endpoint:

- image tools
- audio tools
- video tools
- web capture tools
- PDF tools
- spreadsheet tools
- document tools
- archive tools

If a tool is exposed by `/api/v1/tools/{slug}/convert`, this SDK can call it.

## Tool options

Common option fields are documented in:

- [docs/tool-options.md](./docs/tool-options.md)

## Error handling

The SDK raises typed exceptions:

- `ConvertAndStoreError`
- `ApiError`
- `AuthenticationError`
- `NetworkError`
- `ValidationError`

Example:

```python
from convertandstore import AuthenticationError, ConvertAndStoreClient

client = ConvertAndStoreClient(api_key="bad-token")

try:
    client.get_me()
except AuthenticationError as exc:
    print(exc)
```

## Notes

- Default API base URL: `https://convertandstore.com`
- Enterprise-only features still depend on the plan behind the token you use
- File save helpers are local Python conveniences layered on top of the live download endpoints
