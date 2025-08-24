# Symmetry Detection for MILPs and QCQPs

This repository provides source code for detecting **symmetries** in Mixed-Integer Linear Programs (MILPs) and Quadratically Constrained Quadratic Programs (QCQPs).

---

## 📦 Dependencies

- `scipy`
- `numpy`
- `pynauty`
- `gurobipy`

---

## 💡 Core Idea

The central idea of this project is to encode an MILP/QCQP instance as a **vertex-colored unweighted graph**.  
We then leverage [Nauty](https://pallini.di.uniroma1.it/) to detect automorphisms of this graph, which correspond to **symmetries** of the original optimization problem.  

For theoretical background, refer to [Pfetsch's paper](https://optimization-online.org/wp-content/uploads/2015/11/5209.pdf).

---

## 📂 Code Overview

- **`qcqp_graph_rep.py`**  
  Converts an MILP/QCQP (supported by Gurobi formats such as `.lp` and `.mps`) into a vertex-colored graph.

- **`sym_detect.py`**  
  Provides the main interface for detecting symmetries in a given MILP/QCQP instance.

---

## ▶️ Usage

To detect the **orbit partition** of your instance:

```bash
python sym_detect.py --inspath $YOUR_INSTANCE
```

## 🧪 Example

Several test cases are provided in the root directory. For example, running on `testcase1.lp` yields:

```
Read LP format model from file testcase1.lp
Reading time = 0.00 seconds
obj: 6 rows, 12 columns, 21 nonzeros
Orbit partition: [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11]]

```