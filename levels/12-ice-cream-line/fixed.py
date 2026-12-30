def serve_all(line):
    served = []
    while line:
        served.append(line.pop(0))
    return served
