## Reading List: Linear Algebra

Six pages, in order, from multiplying two matrices to the SVD: the factorisation, its rank-1 approximations, and a Python check of the reconstruction. Needs only school algebra, plus a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication): multiply two matrices entry by entry; compute a full product in the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): the product as a formula, $c_{ij} = \sum_k a_{ik} b_{kj}$, computed five ways: row by column, column at a time, row at a time, as a sum of outer products, in blocks. Associative, distributive, not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$; approximate $A$ with rank-1 terms. A Python example checks the reconstruction.
4. [Outer Product](Outer_Product): the SVD's rank-1 terms. $A = \mathbf u \mathbf v^T$; each entry is a pairwise product, $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. Symmetric and positive definite; its eigenvalues' square roots are the singular values of $A$.
6. [Linear Independence](Linear_Independence): vectors are independent when only the trivial combination gives zero. In matrix form: columns are independent exactly when rank equals the number of vectors.
