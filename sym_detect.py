import numpy as np
import pynauty as nauty
from qcqp_graph_rep import QCQPVertexColoredGraph
import argparse

class NautyGraph:
    def __init__(self,filepath):

        self.vcg = QCQPVertexColoredGraph(filepath)

        self.convert()
    def convert(self):

        nNodes = self.vcg.nNodes

        self.nautyG = nauty.Graph(nNodes,vertex_coloring=self.vcg.partition,directed=False)
        for i in range(self.vcg.edges.shape[0]):
            self.nautyG.connect_vertex(self.vcg.edges[i][0],self.vcg.edges[i][1])

def detect_QCQP_sym(inspath):
    ng = NautyGraph(inspath)
    generators, grpsize1, grpsize2, orbits, numorbits = nauty.autgrp(ng.nautyG)
    # fiter
    generators = np.array(generators)
    generators = generators[generators < ng.vcg.nVarNodes]
    orbits = np.array(orbits)
    orbits = orbits[0:ng.vcg.nVarNodes]
    nOrbits = np.unique(orbits).size
    ratio = (ng.vcg.nVarNodes - nOrbits) / (ng.vcg.nVarNodes - 1)
    return ng.vcg.nVarNodes,nOrbits,ratio

if __name__ == '__main__':

    parser = argparse.ArgumentParser()
    parser.add_argument('--inspath',type=str,default='testcase1.lp')
    args = parser.parse_args()
    inspath = args.inspath

    ng = NautyGraph(inspath)
    generators, grpsize1, grpsize2, orbits, numorbits = nauty.autgrp(ng.nautyG)
    # fiter
    generators = [ list(np.array(g)[np.array(g)<ng.vcg.nVarNodes]) for g in generators]
    orbits = np.array(orbits)
    orbits = orbits[0:ng.vcg.nVarNodes]
    nOrbits = np.unique(orbits).size
    ratio = (ng.vcg.nVarNodes - nOrbits) / (ng.vcg.nVarNodes - 1)

    # get orbit partition (start from 0)
    partition = {}
    for v, rep in enumerate(orbits):
        partition.setdefault(rep, []).append(v)
    partition = partition.values()
    print(f'Orbit partition: {list(partition)}')
