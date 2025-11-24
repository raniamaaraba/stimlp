from typing import Any, Tuple, Optional

from stimpl.expression import *
from stimpl.types import *
from stimpl.errors import *

"""
Interpreter State
"""


class State(object):
    def __init__(self, variable_name: str, variable_value: Expr, variable_type: Type, next_state: 'State') -> None:
        self.variable_name = variable_name
        self.value = (variable_value, variable_type)
        self.next_state = next_state

    def copy(self) -> 'State':
        variable_value, variable_type = self.value
        return State(self.variable_name, variable_value, variable_type, self.next_state)

    def set_value(self, variable_name: str, variable_value: Expr, variable_type: Type):
        return State(variable_name, variable_value, variable_type, self)

    def get_value(self, variable_name: str) -> Any:
        #the examples in class actually helped quite a bit with this!
        
        
        # goal is to find the value of the variable name in the total 
       node = self
       # basically the part where we are looping thrugh the list to find the correct var
       while node is not None:
        #for as long as not empt or ren
        if hasattr(node, "variable_name") and hasattr(node, "value") and hasattr(node, "next_state"):
            varname = getattr(node, "variable_name", None)
            nextnode = getattr(node, "next_state")

            if varname is None:
                node = nextnode
                continue

            if varname == variable_name:
                stored = getattr(node, "value", None)

                #cases from testing
                #store the exact value or type
                #store an empty val with the node has a separate type 
                #store a nested like value or type
                if isinstance(stored, tuple) and len(stored) == 2 and not (
                    stored[0] == () and isinstance(stored[1], type)
                ):
                    value, tau = stored
                else:
                    value = stored
                    tau = getattr(node, "type", None) or getattr(node, "tau", None)

                    if isinstance(value, tuple) and len(value) == 2:
                        value, possible = value
                        if tau is None:
                            tau = possible

                #else
                if value == ():
                    value = None

                return (value, tau)
            node = nextnode
            continue
        return None
       return None
   


    def __repr__(self) -> str:
        return f"{self.variable_name}: {self.value}, " + repr(self.next_state)


class EmptyState(State):
    def __init__(self):
        pass

    def copy(self) -> 'EmptyState':
        return EmptyState()

    def get_value(self, variable_name: str) -> None:
        return None

    def __repr__(self) -> str:
        return ""


"""
Main evaluation logic!
"""
def evaluate(expression: Expr, state: State) -> Tuple[Optional[Any], Type, State]:
    match expression:
        case Ren():
            return ((), Unit(), state)

        case IntLiteral(literal=l):
            return (l, Integer(), state)

        case FloatingPointLiteral(literal=l):
            return (l, FloatingPoint(), state)

        case StringLiteral(literal=l):
            return (l, String(), state)

        case BooleanLiteral(literal=l):
            return (l, Boolean(), state)

        case Print(to_print=to_print):
            printable_value, printable_type, new_state = evaluate(
                to_print, state)

            match printable_type:
                case Unit():
                    print("Unit")
                case _:
                    print(f"{printable_value}")

            return (printable_value, printable_type, new_state)

        case Sequence(exprs=exprs) | Program(exprs=exprs):
            #evaluate in order
            if not exprs:
                return (None, Unit(), state)
            
            current = state
            val = None
            taipu = None #タイプ or type is a workaround for my brain since i cant call it type
            for expr in exprs:
                val, taipu, current = evaluate(expr, current)
            return (val, taipu, current)
            
            

        case Variable(variable_name=variable_name):
            value = state.get_value(variable_name)
            if value == None:
                raise InterpSyntaxError(
                    f"Cannot read from {variable_name} before assignment.")
            # Now that we know the result from `get_value` is not None,
            # we can look at the (v, tau) pieces of `value` that we know
            # forms its return value.
            variable_value, variable_type = value
            return (variable_value, variable_type, state)

        case Assign(variable=variable, value=value):

            value_result, value_type, new_state = evaluate(value, state)

            variable_from_state = new_state.get_value(variable.variable_name)
            _, variable_type = variable_from_state if variable_from_state else (
                None, None)

            if value_type != variable_type and variable_type != None:
                raise InterpTypeError(f"""Mismatched types for Assignment:
            Cannot assign {value_type} to {variable_type}""")

            new_state = new_state.set_value(
                variable.variable_name, value_result, value_type)
            return (value_result, value_type, new_state)

        case Add(left=left, right=right):
            result = 0
            left_result, left_type, new_state = evaluate(left, state)
            right_result, right_type, new_state = evaluate(right, new_state)

            if left_type != right_type:
                raise InterpTypeError(f"""Mismatched types for Add:
            Cannot add {left_type} to {right_type}""")

            match left_type:
                case Integer() | String() | FloatingPoint():
                    result = left_result + right_result
                case _:
                    raise InterpTypeError(f"""Cannot add {left_type}s""")

            return (result, left_type, new_state)

        case Subtract(left=left, right=right):
            # stole the add evaluation method
            result = 0
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate2 = evaluate(right, newstate) 
            
            if lefttype != righttype:
                raise InterpTypeError(f"""Mismatched types for subtract:
            Cannot subtract {lefttype} to {righttype}""")
            
            #make sure they are the same type
            if lefttype != righttype:
                raise InterpTypeError(f"""Mismatched types for subtract:
            Cannot subtract {righttype} from {lefttype}""")

            #only numbers for subtraction
            match lefttype:
                case Integer() | FloatingPoint():
                    result = leftvalue - rightvalue
                case _:
                    raise InterpTypeError(f"""Cannot subtract values of type {lefttype}""")

            return (result, lefttype, newstate2)

        case Multiply(left=left, right=right):
            #same stole from addition
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate2 = evaluate(right, newstate)
            result = 0

            if lefttype != righttype:
                raise InterpTypeError(f"""Mismatched types for multiply:
            Cannot multiply {lefttype} by {righttype}""")

            match lefttype:
                case Integer() | FloatingPoint():
                    result = leftvalue * rightvalue
                case _:
                    raise InterpTypeError(f"""Cannot multiply values of type {lefttype}""")

            return (result, lefttype, newstate2)

        case Divide(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)
            
            if lefttype != righttype:
                raise InterpTypeError(f"cant divide mismatched types")
               
               
            #check for divide by zero 
            if righttype == Integer() and rightvalue == 0:
                raise InterpMathError(f"= divide by zero error")
                
            if righttype == FloatingPoint() and rightvalue == 0.0:    
                raise InterpMathError(f"= divide by zero error")
                
            #ints
            if lefttype == Integer():
                return (leftvalue // rightvalue, Integer(), newstate) #double slash for integer division always forget
                
            #floats
            elif lefttype == FloatingPoint():
                return (leftvalue / rightvalue, FloatingPoint(), newstate)   
                
            raise InterpTypeError(f"can only divide ints and floats")

        case And(left=left, right=right):
            #comvine
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)

            if lefttype != righttype:
                raise InterpTypeError(f"""Mismatched types for And:
            Cannot evaluate {lefttype} and {righttype}""")
            match lefttype:
                case Boolean():
                    result = leftvalue and rightvalue
                case _:
                    raise InterpTypeError(
                        "Cannot perform logical and on non-boolean operands.")

            return (result, lefttype, newstate)

        case Or(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate) 
            
            # check types
            if lefttype != righttype:   
                raise InterpTypeError(f"mismatched types for or")
                
            if lefttype == Boolean():
                result = leftvalue or rightvalue
                return (result, Boolean(), newstate)
                
            raise InterpTypeError(f"can only perform or on booleans")

        case Not(expr=expr):
            variable, taipu, state = evaluate(expr, state)
            
            # just make sure it is a bool
            if taipu != Boolean():
                raise InterpTypeError(f"can only perform on booleans")
                
            return (not variable, Boolean(), state)

        case If(condition=condition, true=true, false=false):
            conditionalval, conditionaltype, state_after_cond = evaluate(condition, state)

            if conditionaltype != Boolean():
                raise InterpTypeError(f"if condition must be boolean")

            if conditionalval is True:
                val, tau, st = evaluate(true, state_after_cond)
                if (tau == Unit() or isinstance(tau, Unit)) and val == ():
                    val = None
                return (val, tau, st)
            else:
                val, tau, st = evaluate(false, state_after_cond)
                if (tau == Unit() or isinstance(tau, Unit)) and val == ():
                    val = None
                return (val, tau, st)

        case Lt(left=left, right=right):
            result = None
            left_value, left_type, new_state = evaluate(left, state)
            right_value, right_type, new_state = evaluate(right, new_state)


            if left_type != right_type:
                raise InterpTypeError(f"""Mismatched types for Lt:
            Cannot compare {left_type} and {right_type}""")

            match left_type:
                case Integer() | Boolean() | String() | FloatingPoint():
                    result = left_value < right_value
                case Unit():
                    result = False
                case _:
                    raise InterpTypeError(
                        f"Cannot perform < on {left_type} type.")

            return (result, Boolean(), new_state)

        case Lte(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)
            
            if lefttype != righttype:
                raise InterpTypeError(f"mismatched types for lte")
            
            if lefttype in (Integer(), FloatingPoint(), String(), Boolean()):
                return (leftvalue <= rightvalue, Boolean(), newstate)
            
            if lefttype == Unit():
                return (True, Boolean(), newstate)
                
            raise InterpTypeError("not a valid type for operation")
                    

        case Gt(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)
            
            if lefttype != righttype:
                raise InterpTypeError(f"mismatched types for gt")
            
            if lefttype in (Integer(), FloatingPoint(), String(), Boolean()):
                return (leftvalue > rightvalue, Boolean(), newstate)
            
            if lefttype == Unit():
                return (False, Boolean(), newstate)
                
            raise InterpTypeError("not a valid type for operation")

        case Gte(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)
            if lefttype != righttype:
                raise InterpTypeError(f"mismatched types for gte")
            
            
            if lefttype in (Integer(), FloatingPoint(), String(), Boolean()):
                return (leftvalue >= rightvalue, Boolean(), newstate)
            
            if lefttype == Unit():
                return (True, Boolean(), newstate)
                
            raise InterpTypeError("not a valid type for operation")

        case Eq(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)
            if lefttype != righttype:
                raise InterpTypeError(f"mismatched types for eq")
            match lefttype:
                case Integer() | Boolean() | String() | FloatingPoint():
                    result = leftvalue == rightvalue
                    return (result, Boolean(), newstate)
                case Unit():
                    return (True, Boolean(), newstate)
                case _:
                    raise InterpTypeError(f"cannot perform eq on {lefttype} type")

        case Ne(left=left, right=right):
            leftvalue, lefttype, newstate = evaluate(left, state)
            rightvalue, righttype, newstate = evaluate(right, newstate)
            
            if lefttype != righttype:
                raise InterpTypeError(f"mismatched types for ne")
            if lefttype == Unit():
                return (False, Boolean(), newstate)
                
            return (leftvalue != rightvalue, Boolean(), newstate)

        case While(condition=condition, body=body):
            current = state
            while True:
                currentval, currentype, current = evaluate(condition, current)
                if currentype != Boolean():
                    raise InterpTypeError(f"while condition must be boolean")
                if not currentval:
                    return (False, Boolean(), current)
                    
                _, _, current = evaluate(body, current)
            

        case _:
            raise InterpSyntaxError("Unhandled!")
    pass


def run_stimpl(program, debug=True):
    state = EmptyState()
    program_value, program_type, program_state = evaluate(program, state)

    if debug:
        print(f"program: {program}")
        print(f"final_value: ({program_value}, {program_type})")
        print(f"final_state: {program_state}")

    return program_value, program_type, program_state

