package java_programs;
import java.util.*;

/*
 * To change this template, choose Tools | Templates
 * and open the template in the editor.
 */

/**
 *
 * @author derricklin
 */
public class POWERSET {
    public static ArrayList<ArrayList> powerset(ArrayList arr) {
        if (!arr.isEmpty()) {
            Object first = arr.get(0);
            // Create a new list for the rest to avoid modifying the original input
            ArrayList rest = new ArrayList();
            for (int i = 1; i < arr.size(); i++) {
                rest.add(arr.get(i));
            }
            ArrayList<ArrayList> rest_subsets = powerset(rest);
            ArrayList<ArrayList> output = new ArrayList<ArrayList>();
            for (ArrayList subset : rest_subsets) {
                // Add the subset without the first element
                output.add(subset);
                // Create a new subset that includes the first element
                ArrayList newSubset = new ArrayList();
                newSubset.add(first);
                newSubset.addAll(subset);
                output.add(newSubset);
            }
            return output;
        } else {
            ArrayList empty_set = new ArrayList<ArrayList>();
            empty_set.add(new ArrayList());
            return empty_set;
        }
    }
}