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


        Stack<Double> stack = new Stack<>();

        for (Object token : tokens) {
            if (Double.class.isInstance(token)) {
                stack.push((Double) token);
            } else {
                String operator = (String) token;
                Double b = stack.pop(); // Note: b is the second operand (top of stack)
                Double a = stack.pop(); // Note: a is the first operand (second from top)
                BinaryOperator<Double> bin_op = op.get(operator);
                if (bin_op == null) {
                    throw new IllegalArgumentException("Invalid operator: " + operator);
                }
                Double c = bin_op.apply(a, b); // Correct order: a (first) op b (second)
                stack.push(c);
            }
        }

        return stack.pop();
    }
}