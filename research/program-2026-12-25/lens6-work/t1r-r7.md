## Reading List: Linear Algebra

Six pages, in the order you should read them. It opens with two matrices being multiplied and closes with the SVD. At the end, the SVD: factorisation, rank-1 approximations, and Python code checking that the reconstruction matches. You need no background beyond school algebra, plus a little Python for the SVD example.

1. First page: [Matrix Multiplication](Matrix_Multiplication). Multiply two matrices, one entry at a time. Its interactive stepper takes you through a whole product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) writes the product as one formula, $c_{ij} = \sum_k a_{ik} b_{kj}$. Then it computes that product five ways. Row by column. Column at a time. Row at a time. As a sum of outer products. And in blocks. Three properties come with it. The product is associative and distributive, but not commutative in general.
3. [Singular Value Decomposition](Singular_Value_Decomposition): factorise $A = U \Sigma V^T$ and approximate $A$ with rank-1 terms. The worked Python example ends with a reconstruction check.
4. [Outer Product](Outer_Product): the rank-1 terms from the SVD page. Take $A = \mathbf u \mathbf v^T$. Every entry is a pairwise product, $a_{ij} = u_i v_j$.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ collects the dot products of a set of vectors. Symmetric, and positive definite. Each singular value of $A$ is the root of one of its eigenvalues.
6. [Linear Independence](Linear_Independence) begins with the test itself. Combine the vectors any way you like. Zero comes out only when the combination was trivial. In matrix form: rank on one side, number of columns on the other. Match them, and the vectors are independent.
