def run_steps(steps):
    log = ["open"]
    try:
        for step in steps:
            log.append(step)
            if step == "fail":
                raise ValueError(step)
    except ValueError:
        pass
    finally:
        log.append("close")
    return log
