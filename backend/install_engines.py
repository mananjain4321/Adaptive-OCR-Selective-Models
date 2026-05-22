from bootstrap_runtimes import bootstrap


if __name__ == "__main__":
    result = bootstrap()
    for engine, info in result.items():
        print(engine, info.get("status"), info.get("reason", ""))
