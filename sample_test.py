def calc_avg(items=[]):
    try:
        total = 0
        for i in range(len(items)):
            total = total + items[i]
        return total / len(items)
    except:
        return 0
    