## Reading List: Linear Algebra

Six pages, read in order. It opens with two matrices being multiplied and closes with the SVD. At the end, the SVD: factorisation, rank-1 approximations, and Python code checking that the reconstruction matches. You need no background beyond school algebra, plus a little Python for the SVD example.

1. Start with [Matrix Multiplication](Matrix_Multiplication): build a product entry by entry. Its interactive stepper takes you through a whole product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): the same product as a formula, $c_{ij} = \sum_k a_{ik} b_{kj}$, computed five ways: row by column, column at a time, row at a time, as a sum of outer products, and in blocks. Three properties come with it. The product is associative and distributive, but not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$ and approximate $A$ with rank-1 terms. The worked Python example ends with a reconstruction check.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. $A = \mathbf u \mathbf v^T$ says it in one line: $a_{ij} = u_i v_j$, one pair per entry.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. Symmetric, and positive definite. Each singular value of $A$ is the root of one of its eigenvalues.
6. [Linear Independence](Linear_Independence) starts from the definition itself: the trivial combination is the only one that gives zero. In matrix form: rank on one side, number of columns on the other. Independence means the two numbers are equal.
