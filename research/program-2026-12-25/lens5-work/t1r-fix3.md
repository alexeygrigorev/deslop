## Reading List: Linear Algebra

Six pages, read in order. You start by multiplying two matrices and finish with the SVD. For the SVD you see what the factorisation is and how the rank-1 approximations work, and then you check in Python that the reconstruction matches. School algebra is enough for most of it, but you also need a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication): here you multiply two matrices one entry at a time. The page has an interactive stepper and you use it to compute a full product yourself.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): the same product as a formula, $c_{ij} = \sum_k a_{ik} b_{kj}$, computed five ways: row by column, column at a time, row at a time, as a sum of outer products and in blocks. The page also lists the properties of matrix multiplication. It's associative and distributive but in general it's not commutative.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$ and approximate $A$ with rank-1 terms. You can check the reconstruction yourself with the Python example on this page.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$ is a matrix where we get each entry by multiplying one element of $\mathbf u$ by one element of $\mathbf v$, so $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. This matrix is symmetric and positive definite. If we take the square roots of the eigenvalues of $G$, we get the singular values of $A$.
6. [Linear Independence](Linear_Independence): a set of vectors is independent when only the trivial combination gives zero. If we put these vectors in the columns of a matrix, they're independent exactly when the rank of the matrix equals the number of vectors.
