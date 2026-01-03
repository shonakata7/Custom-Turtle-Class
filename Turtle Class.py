import math
from collections import namedtuple

Memento = namedtuple('Memento', ['x', 'y', 'heading', 'pen'])

class MockTurtle:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.heading = 0.0  # degrees, 0 is east
        self.pen = True

    def forward(self, dist):
        rad = math.radians(self.heading)
        self.x += dist * math.cos(rad)
        self.y += dist * math.sin(rad)

    def back(self, dist):
        self.forward(-dist)

    def left(self, angle):
        self.heading = (self.heading + angle) % 360

    def right(self, angle):
        self.left(-angle)

    def penup(self):
        self.pen = False

    def pendown(self):
        self.pen = True

    def get_memento(self):
        return Memento(self.x, self.y, self.heading, self.pen)

    def set_memento(self, memento):
        self.x = memento.x
        self.y = memento.y
        self.heading = memento.heading
        self.pen = memento.pen

# Abstract Node
class Node:
    def accept(self, visitor):
        method_name = 'visit_' + self.__class__.__name__.lower()
        visit_method = getattr(visitor, method_name, visitor.default_visit)
        return visit_method(self)

# Concrete Nodes
class MoveNode(Node):
    def __init__(self, direction, dist):
        self.direction = direction  # 'forward' or 'back'
        self.dist = dist

class TurnNode(Node):
    def __init__(self, direction, angle):
        self.direction = direction  # 'left' or 'right'
        self.angle = angle

class PenNode(Node):
    def __init__(self, action):
        self.action = action  # 'up' or 'down'

class RepeatNode(Node):
    def __init__(self, count, body):
        self.count = count
        self.body = body  # SequenceNode

class SequenceNode(Node):
    def __init__(self, nodes):
        self.nodes = nodes

# Parser
def tokenize(code):
    # Simple split; assumes [ and ] are separate tokens
    return code.split()

def parse(tokens):
    if not tokens:
        return SequenceNode([])
    return parse_sequence(tokens)

def parse_sequence(tokens):
    nodes = []
    while tokens:
        if tokens[0] == ']':
            tokens.pop(0)
            return SequenceNode(nodes)
        node = parse_command(tokens)
        if node:
            nodes.append(node)
    return SequenceNode(nodes)

def parse_command(tokens):
    if not tokens:
        raise ValueError("Unexpected end of input")
    tok = tokens.pop(0).lower()
    if tok in ('fd', 'forward'):
        if not tokens:
            raise ValueError("Expected distance after forward")
        dist = float(tokens.pop(0))
        return MoveNode('forward', dist)
    elif tok in ('bk', 'back'):
        if not tokens:
            raise ValueError("Expected distance after back")
        dist = float(tokens.pop(0))
        return MoveNode('back', dist)
    elif tok in ('lt', 'left'):
        if not tokens:
            raise ValueError("Expected angle after left")
        angle = float(tokens.pop(0))
        return TurnNode('left', angle)
    elif tok in ('rt', 'right'):
        if not tokens:
            raise ValueError("Expected angle after right")
        angle = float(tokens.pop(0))
        return TurnNode('right', angle)
    elif tok == 'penup':
        return PenNode('up')
    elif tok == 'pendown':
        return PenNode('down')
    elif tok == 'repeat':
        if not tokens:
            raise ValueError("Expected count after repeat")
        count = int(tokens.pop(0))
        if not tokens or tokens.pop(0) != '[':
            raise ValueError("Expected [ after repeat count")
        body = parse_sequence(tokens)
        return RepeatNode(count, body)
    else:
        raise ValueError(f"Unknown command: {tok}")

# Visitors
class ExecutionVisitor:
    def __init__(self, turtle):
        self.turtle = turtle

    def default_visit(self, node):
        raise NotImplementedError(f"No visit method for {node.__class__.__name__}")

    def visit_movenode(self, node):
        if node.direction == 'forward':
            self.turtle.forward(node.dist)
        else:
            self.turtle.back(node.dist)

    def visit_turnnode(self, node):
        if node.direction == 'left':
            self.turtle.left(node.angle)
        else:
            self.turtle.right(node.angle)

    def visit_pennode(self, node):
        if node.action == 'up':
            self.turtle.penup()
        else:
            self.turtle.pendown()

    def visit_repeatnode(self, node):
        for _ in range(node.count):
            node.body.accept(self)

    def visit_sequencenode(self, node):
        for subnode in node.nodes:
            subnode.accept(self)

class MementoCollectorVisitor(ExecutionVisitor):
    def __init__(self, turtle):
        super().__init__(turtle)
        self.mementos = [self.turtle.get_memento()]  # Initial state

    def visit_movenode(self, node):
        super().visit_movenode(node)
        self.mementos.append(self.turtle.get_memento())

    def visit_turnnode(self, node):
        super().visit_turnnode(node)
        self.mementos.append(self.turtle.get_memento())

    def visit_pennode(self, node):
        super().visit_pennode(node)
        self.mementos.append(self.turtle.get_memento())

    # Repeat and sequence handled by super, mementos collected in leaves

class DistanceVisitor:
    def __init__(self):
        self.total = 0.0

    def default_visit(self, node):
        raise NotImplementedError(f"No visit method for {node.__class__.__name__}")

    def visit_movenode(self, node):
        self.total += abs(node.dist)

    def visit_turnnode(self, node):
        pass

    def visit_pennode(self, node):
        pass

    def visit_repeatnode(self, node):
        for _ in range(node.count):
            node.body.accept(self)

    def visit_sequencenode(self, node):
        for subnode in node.nodes:
            subnode.accept(self)

# Example usage (for testing)
if __name__ == "__main__":
    # Sample program
    program = """
    forward 10
    right 90
    forward 10
    repeat 4 [ forward 20 right 90 ]
    """
    tokens = tokenize(program)
    ast = parse(tokens)

    # Execute
    turtle = MockTurtle()
    executor = ExecutionVisitor(turtle)
    ast.accept(executor)
    print(f"Final position: ({turtle.x}, {turtle.y}), heading: {turtle.heading}, pen: {turtle.pen}")

    # Mementos
    turtle = MockTurtle()
    memento_visitor = MementoCollectorVisitor(turtle)
    ast.accept(memento_visitor)
    print(f"Number of mementos: {len(memento_visitor.mementos)}")

    # Distance
    distance_visitor = DistanceVisitor()
    ast.accept(distance_visitor)
    print(f"Total distance: {distance_visitor.total}")

    # For step-by-step, you can apply mementos one by one
    # e.g., turtle.set_memento(memento_visitor.mementos[step])