from __future__ import annotations

from pathlib import Path
from typing import Any, BinaryIO

import requests

from .exceptions import ApiError, AuthenticationError, NetworkError, ValidationError


DEFAULT_BASE_URL = "https://convertandstore.com"
DEFAULT_TIMEOUT = 180
DEFAULT_USER_AGENT = "convertandstore-python/1.0"
MULTI_UPLOAD_TOOLS = {
    "zip-create",
    "tar-create",
    "tar-gz-create",
    "seven-z-create",
    "rar-create",
    "merge-pdf",
}


class ConvertAndStoreClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = max(10, int(timeout))
        self.user_agent = user_agent.strip() or DEFAULT_USER_AGENT
        self.session = session or requests.Session()
        self.bearer_token: str | None = None
        if api_key:
            self.set_api_key(api_key)

    def set_api_key(self, api_key: str) -> None:
        self.set_bearer_token(api_key)

    def set_bearer_token(self, token: str) -> None:
        normalized = token.strip()
        if not normalized:
            raise ValidationError("A bearer token is required.")
        self.bearer_token = normalized

    def clear_token(self) -> None:
        self.bearer_token = None

    def get_status(self) -> dict[str, Any]:
        return self._get_public("/api/v1/status")

    def list_tools(self) -> list[dict[str, Any]]:
        return self._get_public("/api/v1/tools")

    def get_tool(self, slug: str) -> dict[str, Any]:
        self._assert_non_empty(slug, "A tool slug is required.")
        return self._get_public(f"/api/v1/tools/{requests.utils.quote(slug, safe='')}")

    def login_with_password(
        self,
        email: str,
        password: str,
        device_name: str = "Python SDK",
        persist_token: bool = True,
    ) -> dict[str, Any]:
        email = email.strip().lower()
        if not email or not password:
            raise ValidationError("A valid email address and password are required.")

        data = self._post_form_public(
            "/api/v1/desktop/login",
            {
                "email": email,
                "password": password,
                "device_name": device_name.strip() or "Python SDK",
            },
        )
        if persist_token and data.get("token"):
            self.bearer_token = str(data["token"])
        return data

    def logout_desktop(self) -> dict[str, Any]:
        return self._post_form("/api/v1/desktop/logout", {})

    def get_me(self) -> dict[str, Any]:
        return self._get("/api/v1/me")

    def list_files(self, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return self._get("/api/v1/files", params=self._clean_dict(filters or {}))

    def get_file(self, file_id: int | str) -> dict[str, Any]:
        return self._get(f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}")

    def upload_file(
        self,
        upload: str | Path | bytes | bytearray | BinaryIO,
        *,
        folder_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        files = {"upload": self._prepare_upload(upload)}
        data = self._clean_dict(
            {
                "folder_id": folder_id,
                "title": title,
                "description": description,
            }
        )
        return self._post_multipart("/api/v1/files/upload", data, files)

    def replace_file(
        self,
        file_id: int | str,
        upload: str | Path | bytes | bytearray | BinaryIO,
        *,
        title: str | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        files = {"upload": self._prepare_upload(upload)}
        data = self._clean_dict({"title": title, "description": description})
        return self._post_multipart(
            f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/replace",
            data,
            files,
        )

    def encrypt_file(self, file_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/encrypt", {})

    def decrypt_file(self, file_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/decrypt", {})

    def share_file(self, file_id: int | str, is_public: bool = True) -> dict[str, Any]:
        return self._post_form(
            f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/share",
            {"is_public": "1" if is_public else "0"},
        )

    def delete_file(self, file_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/delete", {})

    def move_file(self, file_id: int | str, folder_id: int | str | None = None) -> dict[str, Any]:
        return self._post_form(
            f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/move",
            self._clean_dict({"folder_id": folder_id}),
        )

    def batch_rename_files(
        self,
        file_ids: list[int | str],
        *,
        sequence_type: str = "numeric",
        prefix: str = "",
        suffix: str = "",
        start_at: int | str = 1,
        padding: int = 0,
    ) -> dict[str, Any]:
        normalized_ids = [str(value).strip() for value in file_ids if str(value).strip()]
        if not normalized_ids:
            raise ValidationError("At least one file id is required.")

        data: list[tuple[str, str]] = [
            ("sequence_type", sequence_type),
            ("prefix", prefix),
            ("suffix", suffix),
            ("start_at", str(start_at)),
            ("padding", str(max(0, int(padding)))),
        ]
        data.extend((f"file_ids[{index}]", value) for index, value in enumerate(normalized_ids))
        return self._post_form("/api/v1/files/batch-rename", data)

    def download_file(self, file_id: int | str) -> bytes:
        return self._download_binary(f"/api/v1/files/{requests.utils.quote(str(file_id), safe='')}/download")

    def save_file_download(self, file_id: int | str, destination_path: str | Path) -> Path:
        return self._save_binary(self.download_file(file_id), destination_path)

    def list_folders(self) -> list[dict[str, Any]]:
        return self._get("/api/v1/folders")

    def create_folder(self, name: str) -> dict[str, Any]:
        self._assert_non_empty(name, "A folder name is required.")
        return self._post_form("/api/v1/folders", {"name": name})

    def delete_folder(
        self,
        folder_id: int | str,
        *,
        mode: str = "root",
        target_folder_id: int | str | None = None,
    ) -> dict[str, Any]:
        return self._post_form(
            f"/api/v1/folders/{requests.utils.quote(str(folder_id), safe='')}/delete",
            self._clean_dict({"mode": mode, "target_folder_id": target_folder_id}),
        )

    def list_shared_folders(self) -> list[dict[str, Any]]:
        return self._get("/api/v1/shared-folders")

    def get_shared_folder(self, share_id: int | str) -> dict[str, Any]:
        return self._get(f"/api/v1/shared-folders/{requests.utils.quote(str(share_id), safe='')}")

    def download_shared_folder_file(self, share_id: int | str, file_id: int | str) -> bytes:
        return self._download_binary(
            f"/api/v1/shared-folders/{requests.utils.quote(str(share_id), safe='')}/files/{requests.utils.quote(str(file_id), safe='')}/download"
        )

    def save_shared_folder_file_download(
        self,
        share_id: int | str,
        file_id: int | str,
        destination_path: str | Path,
    ) -> Path:
        return self._save_binary(self.download_shared_folder_file(share_id, file_id), destination_path)

    def share_folder_with_member(self, folder_id: int | str, member_identifier: str) -> dict[str, Any]:
        self._assert_non_empty(member_identifier, "A member email address or public username is required.")
        return self._post_form(
            f"/api/v1/folders/{requests.utils.quote(str(folder_id), safe='')}/share-member",
            {"member_identifier": member_identifier},
        )

    def revoke_folder_member_share(self, folder_id: int | str, share_id: int | str) -> dict[str, Any]:
        return self._post_form(
            f"/api/v1/folders/{requests.utils.quote(str(folder_id), safe='')}/share-member/{requests.utils.quote(str(share_id), safe='')}/revoke",
            {},
        )

    def get_watch_folders(self) -> dict[str, Any]:
        return self._get("/api/v1/watch-folders")

    def create_watch_folder(self, attributes: dict[str, Any]) -> dict[str, Any]:
        return self._post_form("/api/v1/watch-folders", attributes)

    def update_watch_folder(self, rule_id: int | str, attributes: dict[str, Any]) -> dict[str, Any]:
        return self._post_form(f"/api/v1/watch-folders/{requests.utils.quote(str(rule_id), safe='')}", attributes)

    def delete_watch_folder(self, rule_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/watch-folders/{requests.utils.quote(str(rule_id), safe='')}/delete", {})

    def get_team(self) -> dict[str, Any]:
        return self._get("/api/v1/team")

    def update_team(self, attributes: dict[str, Any]) -> dict[str, Any]:
        return self._post_form("/api/v1/team", attributes)

    def invite_team_member(self, email: str, role: str = "member") -> dict[str, Any]:
        email = email.strip().lower()
        if not email or "@" not in email:
            raise ValidationError("A valid team member email address is required.")
        return self._post_form("/api/v1/team/invitations", {"email": email, "role": role})

    def revoke_team_invitation(self, invitation_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/team/invitations/{requests.utils.quote(str(invitation_id), safe='')}/revoke", {})

    def update_team_member_role(self, membership_id: int | str, role: str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/team/members/{requests.utils.quote(str(membership_id), safe='')}/role", {"role": role})

    def remove_team_member(self, membership_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/team/members/{requests.utils.quote(str(membership_id), safe='')}/remove", {})

    def create_team_watch_folder(self, attributes: dict[str, Any]) -> dict[str, Any]:
        return self._post_form("/api/v1/team/watch-folders", attributes)

    def update_team_watch_folder(self, rule_id: int | str, attributes: dict[str, Any]) -> dict[str, Any]:
        return self._post_form(f"/api/v1/team/watch-folders/{requests.utils.quote(str(rule_id), safe='')}", attributes)

    def delete_team_watch_folder(self, rule_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/team/watch-folders/{requests.utils.quote(str(rule_id), safe='')}/delete", {})

    def get_webhooks(self) -> dict[str, Any]:
        return self._get("/api/v1/webhooks")

    def create_webhook(self, name: str, endpoint_url: str, events: list[str]) -> dict[str, Any]:
        self._assert_non_empty(name, "A webhook endpoint name is required.")
        self._assert_non_empty(endpoint_url, "A valid webhook endpoint URL is required.")
        if not events:
            raise ValidationError("At least one webhook event is required.")

        data: list[tuple[str, str]] = [("name", name), ("endpoint_url", endpoint_url)]
        data.extend((f"events[{index}]", event_name.strip()) for index, event_name in enumerate(events) if event_name.strip())
        return self._post_form("/api/v1/webhooks", data)

    def delete_webhook(self, endpoint_id: int | str) -> dict[str, Any]:
        return self._post_form(f"/api/v1/webhooks/{requests.utils.quote(str(endpoint_id), safe='')}/delete", {})

    def get_sync_manifest(self) -> dict[str, Any]:
        return self._get("/api/v1/sync/manifest")

    def update_vault_settings(
        self,
        *,
        vault_enabled: bool | None = None,
        auto_encrypt_uploads: bool | None = None,
    ) -> dict[str, Any]:
        return self._post_form(
            "/api/v1/account/vault",
            self._clean_dict(
                {
                    "vault_enabled": "1" if vault_enabled else "0" if vault_enabled is not None else None,
                    "auto_encrypt_uploads": "1" if auto_encrypt_uploads else "0" if auto_encrypt_uploads is not None else None,
                }
            ),
        )

    def convert_tool(self, slug: str, upload: str | Path | bytes | bytearray | BinaryIO, options: dict[str, Any] | None = None) -> dict[str, Any]:
        self._assert_non_empty(slug, "A tool slug is required.")
        files = {"upload": self._prepare_upload(upload)}
        return self._post_multipart(
            f"/api/v1/tools/{requests.utils.quote(slug, safe='')}/convert",
            self._clean_dict(options or {}),
            files,
        )

    def convert_tool_many(
        self,
        slug: str,
        uploads: list[str | Path | bytes | bytearray | BinaryIO],
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._assert_non_empty(slug, "A tool slug is required.")
        if not uploads:
            raise ValidationError("At least one upload is required.")
        if slug not in MULTI_UPLOAD_TOOLS and len(uploads) > 1:
            raise ValidationError(f"The {slug} tool does not support multiple uploads in one request.")

        files: list[tuple[str, tuple[str, BinaryIO, str]]] = []
        for index, upload in enumerate(uploads):
            field_name = f"uploads[{index}]" if slug in MULTI_UPLOAD_TOOLS else "upload"
            files.append((field_name, self._prepare_upload(upload)))

        return self._post_multipart(
            f"/api/v1/tools/{requests.utils.quote(slug, safe='')}/convert",
            self._clean_dict(options or {}),
            files,
        )

    def convert_tool_from_url(self, slug: str, url: str, options: dict[str, Any] | None = None) -> dict[str, Any]:
        self._assert_non_empty(slug, "A tool slug is required.")
        self._assert_non_empty(url, "A public URL is required.")
        payload = self._clean_dict(options or {})
        payload["url"] = url.strip()
        return self._post_form(f"/api/v1/tools/{requests.utils.quote(slug, safe='')}/convert", payload)

    def take_website_screenshot(self, url: str, options: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.convert_tool_from_url("website-screenshot", url, options)

    def _get_public(self, path: str, params: dict[str, Any] | None = None) -> Any:
        payload = self._request_json("GET", path, token=None, params=params)
        return self._unwrap(payload)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        payload = self._request_json("GET", path, token=self._require_token(), params=params)
        return self._unwrap(payload)

    def _post_form_public(self, path: str, data: dict[str, Any] | list[tuple[str, str]]) -> Any:
        payload = self._request_json("POST", path, token=None, data=data)
        return self._unwrap(payload)

    def _post_form(self, path: str, data: dict[str, Any] | list[tuple[str, str]]) -> Any:
        payload = self._request_json("POST", path, token=self._require_token(), data=data)
        return self._unwrap(payload)

    def _post_multipart(self, path: str, data: dict[str, Any], files: Any) -> Any:
        try:
            payload = self._request_json("POST", path, token=self._require_token(), data=data, files=files)
            return self._unwrap(payload)
        finally:
            self._close_multipart_files(files)

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        token: str | None,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | list[tuple[str, str]] | None = None,
        files: Any = None,
    ) -> dict[str, Any]:
        response = self._send(method, path, token=token, params=params, data=data, files=files)
        text = response.text.strip()
        if not text:
            raise ApiError("The API returned an empty response.", response.status_code)

        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError("The API returned invalid JSON.", response.status_code, exc) from exc

        if not response.ok:
            self._raise_api_error(response.status_code, payload)
        return payload

    def _download_binary(self, path: str) -> bytes:
        response = self._send("GET", path, token=self._require_token())
        if not response.ok:
            try:
                payload = response.json()
            except ValueError:
                payload = {"error": response.text.strip() or f"The API request failed with status {response.status_code}."}
            self._raise_api_error(response.status_code, payload)
        return response.content

    def _send(
        self,
        method: str,
        path: str,
        *,
        token: str | None,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | list[tuple[str, str]] | None = None,
        files: Any = None,
    ) -> requests.Response:
        headers = {
            "Accept": "application/json",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if self.user_agent:
            headers["User-Agent"] = self.user_agent

        try:
            return self.session.request(
                method=method,
                url=f"{self.base_url}/{path.lstrip('/')}",
                params=params,
                data=data,
                files=files,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise NetworkError("The API request failed.", details=exc) from exc

    def _unwrap(self, payload: dict[str, Any]) -> Any:
        if "data" in payload:
            return payload["data"]
        return payload

    def _require_token(self) -> str:
        if not self.bearer_token:
            raise AuthenticationError("An API key or desktop bearer token is required for this request.")
        return self.bearer_token

    def _raise_api_error(self, status: int, payload: dict[str, Any]) -> None:
        message = str(payload.get("error") or payload.get("message") or f"The API request failed with status {status}.")
        if status in {401, 403}:
            raise AuthenticationError(message, status=status, details=payload)
        raise ApiError(message, status=status, details=payload)

    def _prepare_upload(self, upload: str | Path | bytes | bytearray | BinaryIO) -> tuple[str, BinaryIO, str]:
        if isinstance(upload, (str, Path)):
            path = Path(upload)
            if not path.is_file():
                raise ValidationError(f"File not found or not readable: {path}")
            return (path.name, path.open("rb"), self._mime_type_from_name(path.name))

        if isinstance(upload, (bytes, bytearray)):
            from io import BytesIO

            return ("upload.bin", BytesIO(bytes(upload)), "application/octet-stream")

        if hasattr(upload, "read"):
            file_name = getattr(upload, "name", "upload.bin")
            return (Path(str(file_name)).name, upload, self._mime_type_from_name(str(file_name)))

        raise ValidationError("Unsupported upload input. Use a file path, bytes, bytearray, or file-like object.")

    def _save_binary(self, binary: bytes, destination_path: str | Path) -> Path:
        path = Path(destination_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(binary)
        return path

    def _clean_dict(self, values: dict[str, Any]) -> dict[str, Any]:
        cleaned: dict[str, Any] = {}
        for key, value in values.items():
            if value is None:
                continue
            if isinstance(value, str):
                trimmed = value.strip()
                if not trimmed:
                    continue
                cleaned[key] = trimmed
            elif isinstance(value, bool):
                cleaned[key] = "1" if value else "0"
            else:
                cleaned[key] = value
        return cleaned

    def _close_multipart_files(self, files: Any) -> None:
        if isinstance(files, dict):
            values = files.values()
        else:
            values = [value for _, value in files]

        for value in values:
            if isinstance(value, tuple) and len(value) >= 2:
                handle = value[1]
                if hasattr(handle, "close"):
                    try:
                        handle.close()
                    except Exception:
                        pass

    def _assert_non_empty(self, value: str, message: str) -> None:
        if not value.strip():
            raise ValidationError(message)

    def _mime_type_from_name(self, file_name: str) -> str:
        extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
        mime_map = {
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
            "webp": "image/webp",
            "gif": "image/gif",
            "svg": "image/svg+xml",
            "pdf": "application/pdf",
            "mp3": "audio/mpeg",
            "wav": "audio/wav",
            "flac": "audio/flac",
            "ogg": "audio/ogg",
            "m4a": "audio/mp4",
            "aac": "audio/aac",
            "mp4": "video/mp4",
            "mov": "video/quicktime",
            "webm": "video/webm",
            "avi": "video/x-msvideo",
            "mkv": "video/x-matroska",
            "zip": "application/zip",
            "rar": "application/vnd.rar",
            "7z": "application/x-7z-compressed",
            "tar": "application/x-tar",
            "gz": "application/gzip",
            "csv": "text/csv",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "txt": "text/plain",
            "md": "text/markdown",
        }
        return mime_map.get(extension, "application/octet-stream")
