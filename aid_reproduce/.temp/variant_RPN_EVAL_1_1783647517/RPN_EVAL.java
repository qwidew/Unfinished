package java_programs;
import java.util.*;
import java.util.function.BinaryOperator;

/*
 * To change this template, choose Tools | Templates
 * and open the template in the editor.
 */

/**
 *
 * @author derricklin
 */
public class RPN_EVAL {
    public static Double rpn_eval(ArrayList tokens) {
        Map<String, BinaryOperator<Double>> op = new HashMap<String, BinaryOperator<Double>>();
        op.put("+", (a, b) -> a + b);
        op.put("-", (a, b) -> a - b);
        op.put("*", (a, b) -> a * b);
        op.put("/", (a, b) -> a / b);


        Stack<Double> stack = new Stack<Double>();

        for (Object token : tokens) {
            if (Double.class.isInstance(token)) {
                stack.push((Double) token);
            } else {
                String operator = (String) token;
                if (!op.containsKey(operator)) {
                    throw new IllegalArgumentException("Invalid operator: " + operator);
                }
                if (stack.size() < 2) {
                    throw new IllegalArgumentException("Insufficient operands for operator: " + operator);
                }
                Double b = stack.pop();
                Double a = stack.pop();
                Double c = op.get(operator).apply(a, b);
                stack.push(c);
            }
        }

        if (stack.size() != 1) {
            throw new IllegalArgumentException("Invalid RPN expression: stack has " + stack.size() + " elements after evaluation");
        }
        return stack.pop();
    }
}