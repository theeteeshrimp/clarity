# Clarity Example: Fibonacci

fn fibonacci(n: Int) -> Int:
    if n <= 1:
        return n
    end
    return fibonacci(n - 1) + fibonacci(n - 2)
end

fn main():
    for i in 0..15:
        let result = fibonacci(i)
        print("fib(" ++ to_string(i) ++ ") = " ++ to_string(result))
    end
end
