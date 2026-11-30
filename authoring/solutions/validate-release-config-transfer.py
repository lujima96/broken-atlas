def public_config(config):
    return {k:v for k,v in config.items() if k in {"revision","model_version","corpus_version","prompt_version"}}
