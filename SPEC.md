# Clarity Programming Language Specification
# Version 0.1 — "Easy for LLMs, readable for humans"

## Design Principles
1. EXPLICIT over implicit — no hidden behaviour
2. CONSISTENT patterns — same shape for same kind of thing
3. MINIMAL punctuation — only what's needed for unambiguity
4. STRONG typing with inference — types declared or inferred, never dynamic
5. FLAT namespace — no inheritance hierarchies, use composition
6. PURE by default — mutation requires explicit `mut` keyword

---

## 1. Comments
# Single-line comment
# No multi-line comments — use multiple single-line comments

## 2. Types
# Primitives
Int          # 64-bit signed integer
Float        # 64-bit float
Bool         # true | false
String       # UTF-8 string
Nil          # null value

# Composite
List<T>      # ordered collection
Map<K, V>    # key-value map
Option<T>    # Some(T) | None — no nulls, use Option
Result<T, E> # Ok(T) | Err(E) — explicit error handling

# Function types
(Int, Int) -> Int    # takes two Ints, returns Int
() -> String         # takes nothing, returns String

## 3. Variables
let name: String = "Alice"     # immutable binding
let count = 42                  # type inferred as Int
let mut score = 0               # mutable binding
score = score + 1               # mutation allowed

# Re-binding (shadowing) allowed
let x = 10
let x = x + 1   # shadows previous x

## 4. Functions
# Named function
fn add(a: Int, b: Int) -> Int:
    return a + b
end

# Short form for single-expression functions
fn double(n: Int) -> Int = n * 2

# No return value
fn greet(name: String):
    print("Hello, " ++ name)
end

# Multiple return values via tuple
fn divide(a: Int, b: Int) -> Result<Int, String>:
    if b == 0:
        return Err("division by zero")
    end
    return Ok(a / b)
end

# Higher-order functions
fn apply(value: Int, fn(x: Int) -> Int) -> Int:
    return fn(value)
end

# Pipe operator
let result = 5 |> double |> add(3)

## 5. Control Flow

# If / else if / else
if x > 10:
    print("big")
else if x > 5:
    print("medium")
else:
    print("small")
end

# If as expression
let label =
    if x > 10: "big"
    else if x > 5: "medium"
    else: "small"
    end

# Pattern matching (replaces switch/case)
let description = match value:
    case 0: "zero"
    case 1: "one"
    case n if n < 10: "small number"
    case n: "number: " ++ to_string(n)
    end

# Match on Option
let msg = match maybe_value:
    case Some(v): "got " ++ to_string(v)
    case None: "nothing"
    end

# Match on Result
let val = match result:
    case Ok(v): v
    case Err(e): handle_error(e)
    end

# While loop
mut i = 0
while i < 10:
    print(to_string(i))
    i = i + 1
end

# For loop (range-based)
for i in 0..10:
    print(to_string(i))
end

# For loop (collection)
for item in items:
    process(item)
end

# For with index
for i, item in enumerate(items):
    print(to_string(i) ++ ": " ++ item)
end

## 6. Structs (data types)
struct Point:
    x: Float
    y: Float
end

struct User:
    name: String
    age: Int
    email: Option<String>
end

# Construction
let p = Point { x: 1.0, y: 2.0 }
let user = User { name: "Alice", age: 30, email: Some("alice@example.com") }

# Field access
print(p.x)
print(user.name)

# Functional update (immutable copy with changes)
let p2 = Point { p | x: 3.0 }

## 7. Interfaces (traits)
trait Printable:
    fn to_string(self) -> String
end

trait Serializable:
    fn serialize(self) -> String
    fn deserialize(input: String) -> Result<Self, String>
end

# Implementing a trait
impl Printable for Point:
    fn to_string(self) -> String:
        return "(" ++ to_string(self.x) ++ ", " ++ to_string(self.y) ++ ")"
    end
end

## 8. Enums (sum types)
enum Shape:
    Circle { radius: Float }
    Rectangle { width: Float, height: Float }
    Triangle { base: Float, height: Float }
end

enum Color:
    Red
    Green
    Blue
    Custom { r: Int, g: Int, b: Int }
end

# Using enums
fn area(shape: Shape) -> Float:
    return match shape:
        case Circle { radius }: 3.14159 * radius * radius
        case Rectangle { width, height }: width * height
        case Triangle { base, height }: 0.5 * base * height
        end
end

## 9. Error Handling
# Result type is the primary error mechanism — no exceptions
fn parse_int(input: String) -> Result<Int, String>:
    # built-in parse returns Result
    return builtins.parse_int(input)
end

# The `?` operator — propagate error if Err, unwrap if Ok
fn parse_and_double(input: String) -> Result<Int, String>:
    let value = parse_int(input)?   # returns Err early if parse fails
    return Ok(value * 2)
end

## 10. Lists
let numbers = [1, 2, 3, 4, 5]
let empty: List<Int> = []
let doubled = numbers |> map(fn(n) = n * 2)
let evens = numbers |> filter(fn(n) = n % 2 == 0)
let sum = numbers |> reduce(fn(a, b) = a + b, 0)

# List comprehension
let squares = [n * n for n in numbers]
let even_squares = [n * n for n in numbers if n % 2 == 0]

## 11. Maps
let ages = Map { "Alice" => 30, "Bob" => 25 }
let alice_age = ages["Alice"]    # returns Option<Int>

## 12. Modules
# File: math_utils.cl
module math_utils

export fn square(n: Int) -> Int:
    return n * n
end

export fn cube(n: Int) -> Int:
    return n * n * n
end

fn helper():  # not exported
    ...
end

# File: main.cl
import math_utils

let result = math_utils.square(5)

# Selective import
import math_utils.{square, cube}

# Aliasing
import math_utils as mu

## 13. String Interpolation
let name = "Alice"
let greeting = "Hello, {name}!"
let info = "Name: {name}, Age: {age}"

## 14. Operators
# Arithmetic: + - * / % **
# Comparison: == != < > <= >=
# Logical: and or not
# String: ++ (concatenation)
# Assignment: = (no := confusion)
# Mutation: = (on mut bindings)
# Pipe: |>
# Error propagation: ?

## 15. Built-in Functions
print(value)           # print to stdout
to_string(value)       # convert to string
to_int(value)          # parse to Int
to_float(value)        # parse to Float
len(collection)        # length of list/map/string
range(start, end)      # generate range
enumerate(collection)  # index-value pairs
type_of(value)         # return type name as string

## 16. Concurrency (basic)
# Spawn a task
let handle = spawn:
    compute_heavy_thing()
end

# Await result
let result = await handle

# Channels
let channel = channel<Int>()
channel.send(42)
let value = channel.receive()

## 17. No Null — Use Option
# There is no `null` in Clarity. Use Option<T>.
fn find_user(id: Int) -> Option<User>:
    if id in database:
        return Some(database[id])
    else:
        return None
    end
end

## 18. Entry Point
# Every program starts at `main`
fn main():
    print("Hello, Clarity!")
end
