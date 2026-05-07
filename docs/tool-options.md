# Tool option fields

Tool conversion methods accept option dictionaries:

- `convert_tool(slug, upload, options=None)`
- `convert_tool_many(slug, uploads, options=None)`
- `convert_tool_from_url(slug, url, options=None)`
- `take_website_screenshot(url, options=None)`

## Common image options

- `width`
- `height`
- `fit`
- `crop_enabled`
- `crop_x`
- `crop_y`
- `crop_width`
- `crop_height`
- `rotate_angle`
- `flip_direction`
- `grayscale`
- `watermark_text`
- `output_format`
- `quality`

## Archive options

- `archive_name`

## PDF options

- `page_range`
- `page_order`
- `pdf_password`
- `dpi`
- `image_format`

## Audio and video options

- `quality_preset`
- `gif_width`
- `gif_fps`
- `audio_bitrate`
- `time_offset`
- `thumbnail_width`

## Website screenshot options

- `url`
- `viewport_width`
- `viewport_height`
- `delay_ms`
- `output_format`

## Example

```python
client.convert_tool(
    "image-editor",
    "./photo.jpg",
    {
        "width": 1600,
        "height": 900,
        "fit": "cover",
        "crop_enabled": 1,
        "crop_x": 80,
        "crop_y": 40,
        "crop_width": 1280,
        "crop_height": 720,
        "output_format": "webp",
        "quality": 82,
    },
)
```
