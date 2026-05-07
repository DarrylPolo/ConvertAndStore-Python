from convertandstore import ConvertAndStoreClient


def main() -> None:
    client = ConvertAndStoreClient(api_key="your-api-key")
    tools = client.list_tools()
    me = client.get_me()

    print(f"Loaded {len(tools)} tools")
    print(f"Signed in as {me['email']} on {me['plan_code']}")


if __name__ == "__main__":
    main()
