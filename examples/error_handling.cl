# Clarity Example: Error Handling with Result and Option

fn safe_divide(a: Int, b: Int) -> Result<Int, String>:
    if b == 0:
        return Err("division by zero")
    end
    return Ok(a / b)
end

fn find_in_list(items: List<Int>, target: Int) -> Option<Int>:
    for i in range(0, len(items)):
        if items[i] == target:
            return Some(i)
        end
    end
    return None
end

fn chain_computation(input: Int) -> Result<Int, String>:
    let divided = safe_divide(100, input)?
    let doubled = divided * 2
    return Ok(doubled)
end

fn main():
    # Test Result type
    print("=== Result / Error Handling ===")
    let r1 = safe_divide(10, 3)
    let r2 = safe_divide(10, 0)

    match r1:
        case Ok(v): print("10 / 3 = " ++ to_string(v))
        case Err(e): print("Error: " ++ e)
        end

    match r2:
        case Ok(v): print("10 / 0 = " ++ to_string(v))
        case Err(e): print("Error: " ++ e)
        end

    # Test Option type
    print("")
    print("=== Option Type ===")
    let numbers = [10, 20, 30, 40, 50]
    let found = find_in_list(numbers, 30)
    let missing = find_in_list(numbers, 99)

    match found:
        case Some(idx): print("Found 30 at index " ++ to_string(idx))
        case None: print("30 not found")
        end

    match missing:
        case Some(idx): print("Found 99 at index " ++ to_string(idx))
        case None: print("99 not found")
        end

    # Test ? operator (error propagation)
    print("")
    print("=== Error Propagation ===")
    let c1 = chain_computation(5)
    let c2 = chain_computation(0)

    match c1:
        case Ok(v): print("chain(5) = " ++ to_string(v))
        case Err(e): print("chain(5) error: " ++ e)
        end

    match c2:
        case Ok(v): print("chain(0) = " ++ to_string(v))
        case Err(e): print("chain(0) error: " ++ e)
        end
end
