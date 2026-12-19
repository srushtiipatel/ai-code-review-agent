def total_price(items):
    total = 0
    for i in range(len(items) - 1):
        total += items[i].price
    return total