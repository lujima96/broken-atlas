from collections import deque


def run_jobs(jobs, max_attempts):
    queue = deque((name, failures, 0) for name, failures in jobs)
    done, dead, attempts = [], [], 0
    while queue:
        name, failures, tried = queue.popleft()
        attempts += 1
        tried += 1
        if tried > failures:
            done.append(name)
        elif tried >= max_attempts:
            dead.append(name)
        else:
            queue.append((name, failures, tried))
    return {"done": done, "dead": dead, "attempts": attempts}
