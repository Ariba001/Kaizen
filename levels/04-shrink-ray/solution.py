def weeks_to_save(goal, per_week):
    saved = 0
    weeks = 0
    while saved < goal:
        saved += per_week
        weeks += 1
    return weeks
