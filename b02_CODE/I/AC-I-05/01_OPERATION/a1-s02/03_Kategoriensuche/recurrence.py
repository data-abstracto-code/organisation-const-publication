def recurrence(reach):
    return [i for i,t in enumerate(reach) if i in t]
