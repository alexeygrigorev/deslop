## Reading List: Linear Algebra

Six pages, read in order. You start by multiplying two matrices and finish with the SVD: what the factorisation is, how the rank-1 approximations work, and a Python check that the reconstruction matches. The only background you need is school algebra, plus a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication): multiply two matrices entry by entry, and compute a full product yourself with the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): the same product as a formula, $c_{ij} = \sum_k a_{ik} b_{kj}$, computed five ways: row by column, column at a time, row at a time, as a sum of outer products, and in blocks. The properties are listed too: associative, distributive, and not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$ and approximate $A$ with rank-1 terms. A Python example checks the reconstruction.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$, and every entry is a pairwise product, $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. It is symmetric and positive definite, and the singular values of $A$ are the square roots of its eigenvalues.
6. [Linear Independence](Linear_Independence): a set of vectors is independent when only the trivial combination gives zero. In matrix form: the columns are independent exactly when the rank equals the number of vectors.
