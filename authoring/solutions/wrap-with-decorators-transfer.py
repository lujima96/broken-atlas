def close_order(resources, fail_at):
    log = []
    opened = []
    for name in resources:
        log.append("open:" + name)
        opened.append(name)
        if name == fail_at:
            break
    for name in reversed(opened):
        log.append("close:" + name)
    return log
