package java_programs;
import java.util.*;
import java.lang.Math.*;

/**
 * This method computes the shortest path lengths between all pairs of nodes in a graph using the Floyd-Warshall algorithm. It takes the number of nodes and a map of edge lengths as inputs, initializing a result map with zero-length paths for self-loops, direct edge weights where available, and infinity (INF) for missing edges. The algorithm then iteratively updates path lengths by considering each node as an intermediate point, comparing existing paths with potential shorter routes through the intermediate node. The output is a map containing the shortest path lengths between every node pair,...
 */
public class SHORTEST_PATH_LENGTHS {
    // Define Infinite as a large enough value. This value will be used
    // for vertices not connected to each other
    final static int INF = 99999;
    public static Map<List<Integer>,Integer> shortest_path_lengths(int numNodes, Map<List<Integer>,Integer> length_by_edge) {
        Map<List<Integer>,Integer> length_by_path = new HashMap<>();
        for (int i = 0; i < numNodes; i++) {
            for (int j =0; j < numNodes; j++) {
                List<Integer> edge = new ArrayList<>(Arrays.asList(i,j));
                if (i == j) {
                    length_by_path.put(edge, 0);
                }
                else if (length_by_edge.containsKey(edge) ) {
                    length_by_path.put(edge, length_by_edge.get(edge));
                } else {
                    length_by_path.put(edge, INF);
                }
            }
        }
        for (int k = 0; k < numNodes; k++) {
            for (int i = 0; i < numNodes; i++) {
                for (int j = 0; j < numNodes; j++) {
                    int update_length = Math.min(length_by_path.get(Arrays.asList(i,j)),
                                                 sumLengths(length_by_path.get(Arrays.asList(i,k)),
                                                            length_by_path.get(Arrays.asList(k,j))));
                    length_by_path.put(Arrays.asList(i,j), update_length);
                }
            }
        }
        return length_by_path;
    }

    static private int sumLengths(int a, int b) {
        if(a == INF || b == INF) {
            return INF;
        }
        return a + b;
    }

}