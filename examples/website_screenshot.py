from convertandstore import ConvertAndStoreClient


def main() -> None:
    client = ConvertAndStoreClient(api_key="your-api-key")
    result = client.take_website_screenshot(
        "https://example.com",
        {
            "viewport_width": 1440,
            "viewport_height": 1024,
            "delay_ms": 1200,
        },
    )

    print(result["download_url"])


if __name__ == "__main__":
    main()
