## Reading List: Linear Algebra

Six pages, read in order. It starts with multiplying two matrices and ends with the SVD. The SVD part covers the factorisation, the rank-1 approximations, and a Python check that the reconstruction matches. The only background you need is school algebra, plus a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication) walks through multiplying two matrices entry by entry. An interactive stepper lets you compute a full product yourself.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): the same product as a formula, $c_{ij} = \sum_k a_{ik} b_{kj}$, computed five ways: row by column, column at a time, row at a time, as a sum of outer products, and in blocks. The properties are listed too: associative, distributive, and not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$ and approximate $A$ with rank-1 terms. The worked Python example ends with a reconstruction check.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$, and every entry is a pairwise product, $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. It's symmetric and positive definite, and the singular values of $A$ are the square roots of its eigenvalues.
6. [Linear Independence](Linear_Independence): a set of vectors is independent when only the trivial combination gives zero. In matrix form: count the columns, count the rank. Independence means the two numbers are equal.
