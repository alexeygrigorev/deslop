## Reading List: Linear Algebra

Six pages. Start at the top and work down. It opens with two matrices being multiplied and closes with the SVD. At the end, the SVD: factorisation, rank-1 approximations, and Python code checking that the reconstruction matches. You need no background beyond school algebra, plus a little Python for the SVD example.

1. First page: [Matrix Multiplication](Matrix_Multiplication). Multiply two matrices, one entry at a time. Its interactive stepper takes you through a whole product.
2. On [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) the product is one formula: $c_{ij} = \sum_k a_{ik} b_{kj}$. Then it computes that product five ways. Row by column. Column at a time. Row at a time. As a sum of outer products. And in blocks. Three properties come with it. The product is associative and distributive, but not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$ and approximate $A$ with rank-1 terms. The worked Python example ends with a reconstruction check.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. Take $A = \mathbf u \mathbf v^T$. Each entry $a_{ij} = u_i v_j$ pairs one number from u with one from v.
5. [Gram Matrices](Gram_Matrices): take a set of vectors and form $G = A^T A$. Its entries are their pairwise dot products. Symmetric, and positive definite. Each singular value of $A$ is the root of one of its eigenvalues.
6. [Linear Independence](Linear_Independence) opens with a test. Combine the vectors any way you like. Zero shows up only for the trivial one. In matrix form: rank on one side, number of columns on the other. Match them, and the vectors are independent.
