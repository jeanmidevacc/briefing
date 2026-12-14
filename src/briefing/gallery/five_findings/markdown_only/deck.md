---
title: Five things we learned
subtitle: What 200 users watched, rated and were recommended
by: The recommendations team
date: December 2026
footer: Recommendations team · Internal
source: What 200 users watched, the recsys sample of bf.datasets
accent: #be185d
output: deck
---

## The top 10% of films get 24% of the views {#concentration}

```chart bar
film (most watched first), Views
1, 130
2, 121
3, 111
4, 87
5, 87
6, 85
7, 83
8, 80
9, 75
10, 64
11, 62
12, 61
13, 58
14, 57
15, 55
16, 55
17, 51
18, 50
19, 50
20, 47
21, 46
22, 46
23, 46
24, 44
25, 43
26, 42
27, 41
28, 40
29, 38
30, 38
31, 38
32, 38
33, 37
34, 36
35, 35
36, 35
37, 35
38, 35
39, 34
40, 32
41, 32
42, 32
43, 32
44, 31
45, 31
46, 31
47, 30
48, 30
49, 30
50, 29
51, 29
52, 29
53, 29
54, 29
55, 29
56, 28
57, 27
58, 26
59, 25
60, 25
61, 25
62, 25
63, 24
64, 24
65, 24
66, 23
67, 23
68, 23
69, 23
70, 23
71, 23
72, 22
73, 22
74, 22
75, 22
76, 21
77, 21
78, 21
79, 21
80, 21
81, 20
82, 20
83, 19
84, 19
85, 19
86, 18
87, 18
88, 18
89, 18
90, 17
91, 17
92, 17
93, 16
94, 15
95, 15
96, 10
highlight: 1, 2, 3, 4, 5, 6, 7, 8, 9
```

Views per film, most watched first: the top 9 of 96 films in the darker colour.

## Documentary is the most watched genre {#genres}

```chart bar
genre, Views
Documentary, 880
Animation, 766
Thriller, 555
Sci-fi, 506
Comedy, 442
Drama, 412
highlight: Documentary
```

25% of all views; the other genres follow closely.

## 64% of ratings are 4 or 5 stars {#ratings}

```chart bar
rating, Ratings
1 ★, 28
2 ★, 261
3 ★, 1007
4 ★, 1444
5 ★, 821
highlight: 4 ★, 5 ★
```

The mean rating is 3.8 stars: users mostly watch what they expect to like.

## The personal model recommends 96 films, not 29 {#coverage}

```chart bar
model, % of the catalogue
Personal, 100
Most popular, 30.2
highlight: Personal
```

Recommending the most popular films shows 29 films to everyone.

## Half the users watched 18 films or fewer {#users}

```chart bar
films watched, Users
5, 4
6, 3
7, 11
8, 12
9, 10
10, 7
11, 3
12, 6
13, 9
14, 7
15, 6
16, 11
17, 10
18, 7
19, 10
20, 8
21, 2
22, 8
23, 11
24, 6
25, 9
26, 8
27, 11
28, 4
29, 9
30, 8
highlight: 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18
```

Films watched per user; one user watched 30.

::: closing
Questions?
Next: test the personal model on 10% of users
recommendations@example.com
:::
