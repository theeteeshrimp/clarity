# Clarity Example: Structs, Enums, and Pattern Matching

struct Point:
    x: Float
    y: Float
end

enum Shape:
    Circle { radius: Float }
    Rectangle { width: Float, height: Float }
    Triangle { base: Float, height: Float }
end

fn area(shape: Shape) -> Float:
    return match shape:
        case Circle { radius }: 3.14159 * radius * radius
        case Rectangle { width, height }: width * height
        case Triangle { base, height }: 0.5 * base * height
        end
end

fn main():
    # Create shapes using struct-like construction
    let c = Shape.Circle { radius: 5.0 }
    let r = Shape.Rectangle { width: 4.0, height: 6.0 }

    print("Circle area: " ++ to_string(area(c)))
    print("Rectangle area: " ++ to_string(area(r)))
end
