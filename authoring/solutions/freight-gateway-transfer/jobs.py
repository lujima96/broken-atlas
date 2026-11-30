from collections import deque


def run_queue(jobs, handler, max_attempts, completed):
    queue = deque((job, 0) for job in jobs)
    result = {"done": [], "skipped": [], "dead": [], "attempts": 0}
    while queue:
        job, tried = queue.popleft()
        if job["id"] in completed:
            result["skipped"].append(job["id"])
            continue
        result["attempts"] += 1
        try:
            handler(job)
        except TimeoutError:
            tried += 1
            if tried >= max_attempts:
                result["dead"].append(job["id"])
            else:
                queue.append((job, tried))
            continue
        except ValueError:
            result["dead"].append(job["id"])
            continue
        completed.add(job["id"])
        result["done"].append(job["id"])
    return result
