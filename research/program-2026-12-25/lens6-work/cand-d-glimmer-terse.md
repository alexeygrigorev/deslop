## Reading List: Linear Algebra

Six pages, in order. Start: matrix multiplication. Finish: SVD. Only background: school algebra, plus a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication): Multiply two matrices entry by entry. Compute a full product with the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): Same product: $c_{ij} = \sum_k a_{ik} b_{kj}$. Five ways: row by column, column at a time, row at a time, as a sum of outer products, in blocks. Properties: associative, distributive, not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): Factorise $A = U \Sigma V^T$. Approximate $A$ with rank-1 terms. Python example checks the reconstruction.
4. [Outer Product](Outer_Product): Rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$. Every entry is a pairwise product: $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. $G$ is symmetric and positive definite. Singular values of $A$ are the square roots of the eigenvalues of the Gram matrix.
6. [Linear Independence](Linear_Independence): A set of vectors is independent when only the trivial combination gives zero. In matrix form: the columns are independent exactly when the rank equals the number of vectors.