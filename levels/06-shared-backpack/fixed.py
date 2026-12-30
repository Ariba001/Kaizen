def with_item(bag, item):
    new_bag = list(bag)
    new_bag.append(item)
    return [bag, new_bag]
