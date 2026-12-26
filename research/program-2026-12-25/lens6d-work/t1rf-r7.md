## Reading List: Linear Algebra

Six pages follow, in reading order. Multiplication of two matrices comes first, the SVD last. On the SVD pages you get the factorisation itself and the rank-1 approximations built from it. A Python example checks the reconstruction. Nothing here goes much past school algebra. The SVD example also asks for a little Python.

1. [Matrix Multiplication](Matrix_Multiplication): how a single entry of the product comes about when two matrices are multiplied. Then you compute a full product yourself with the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): Written as a formula, the product is $c_{ij} = \sum_k a_{ik} b_{kj}$. Five ways to compute it follow. Row by column. A column at a time. A row at a time. As a sum of outer products. In blocks. The page also lists the properties. It says that matrix multiplication is associative and distributive, and that in general you can't swap the two matrices because the product isn't commutative.
3. [Singular Value Decomposition](Singular_Value_Decomposition): here you factorise $A$ as $A = U \Sigma V^T$ and then use the rank-1 terms to get an approximation of $A$. There's also a Python example that checks the reconstruction of $A$.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$ builds the matrix entry by entry out of pairs: $a_{ij} = u_i v_j$, one element of $\mathbf u$ times one element of $\mathbf v$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. This matrix is symmetric and positive definite. Take square roots of the eigenvalues and you have the singular values of $A$.
6. [Linear Independence](Linear_Independence): the vectors in a set are independent when the trivial combination is the only one that gives zero. If we put the vectors in a matrix as columns, they're independent exactly when its rank equals the number of vectors.
