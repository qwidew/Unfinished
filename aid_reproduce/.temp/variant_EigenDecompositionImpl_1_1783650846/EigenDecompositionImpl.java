package org.apache.commons.math.linear;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import org.apache.commons.math.MathRuntimeException;
import org.apache.commons.math.MaxIterationsExceededException;
import org.apache.commons.math.util.MathUtils;

public class EigenDecompositionImpl implements EigenDecomposition {

    private static final double TOLERANCE = 100 * MathUtils.EPSILON;
    private static final double TOLERANCE_2 = TOLERANCE * TOLERANCE;
    private double splitTolerance;
    private double[] main;
    private double[] secondary;
    private double[] squaredSecondary;
    private TriDiagonalTransformer transformer;
    private double lowerSpectra;
    private double upperSpectra;
    private double minPivot;
    private double sigma;
    private double sigmaLow;
    private double tau;
    private double[] work;
    private int pingPong;
    private double qMax;
    private double eMin;
    private int    tType;
    private double dMin;
    private double dMin1;
    private double dMin2;
    private double dN;
    private double dN1;
    private double dN2;
    private double g;
    private double[] realEigenvalues;
    private double[] imagEigenvalues;
    private ArrayRealVector[] eigenvectors;
    private RealMatrix cachedV;
    private RealMatrix cachedD;
    private RealMatrix cachedVt;

    public EigenDecompositionImpl(final RealMatrix matrix, final double splitTolerance) throws InvalidMatrixException {
    }

    public EigenDecompositionImpl(final double[] main, double[] secondary, final double splitTolerance) throws InvalidMatrixException {
    }

    private boolean flipIfWarranted(final int n, final int step) {
        if (1.5 * work[pingPong] < work[4 * (n - 1) + pingPong]) {
            // flip array
            int j = 4 * n - 1;
            for (int i = 0; i < j; i += 4) {
                for (int k = 0; k < 4; k += step) {
                    final double tmp = work[i + k];
                    work[i + k] = work[j - k];
                    work[j - k] = tmp;
                }
                j -= 4;
            }
            return true;
        }
        return false;
    }
}