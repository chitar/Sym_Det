import gurobipy as grb
from scipy.sparse import coo_matrix
import numpy as np

class QCQP:
    def __init__(self,filepath=None):
        self.Qs = None
        self.ps = None
        self.bs = None
        self.lbs = None
        self.ubs = None
        self.nVar = 0
        self.nCons = 0
        if filepath:
            self.read(filepath)

    def read(self,filepath):
        self.Qs,self.ps,self.bs,self.lbs,self.ubs = self.readCoefs(filepath)
        self.nVar = self.Qs[0].shape[0]
        self.nCons = len(self.Qs)-1

    def get_coeff_from_QC(self,m,qc):

        rhs = qc.QCRHS
        sense = qc.QCSense
        oriObj = m.getObjective()
        m.setObjective(m.getQCRow(qc))
        m.update()
        # get Q
        Q = m.getQ()
        # get p
        p = m.getAttr("Obj", m.getVars())
        # recover
        m.setObjective(oriObj)
        m.update()
        return Q,p,sense,rhs


    def get_coeff_from_LC(self, m, lc):

        rhs = lc.RHS
        sense = lc.Sense
        oriObj = m.getObjective()
        m.setObjective(m.getRow(lc))
        m.update()
        # get p
        p = m.getAttr("Obj", m.getVars())
        # recover
        m.setObjective(oriObj)
        m.update()
        return p,sense,rhs


    def readCoefs(self,filepath):
        m = grb.read(filepath)

        # model sense
        objSense = m.ModelSense  # 1 for minimization, -1 for maximization

        Qs = []
        ps = []
        bs = []

        # get Q^0 and p^0
        Q_obj = m.getQ()
        p_obj = m.getAttr("Obj", m.getVars())
        p_obj = np.array(p_obj)
        b_obj = 0

        if objSense<0:
            Q_obj = -Q_obj
            p_obj = -p_obj
            objSense = 1


        Qs.append(Q_obj)
        ps.append(p_obj)
        bs.append(b_obj)

        # get Q^k and p^k
        lConss = m.getConstrs()
        qConss = m.getQConstrs()
        conss = lConss + qConss
        for c in conss:
            if isinstance(c,grb.QConstr):
                Q, p, cSense, b = self.get_coeff_from_QC(m, c)
            elif isinstance(c,grb.Constr):
                p, cSense, b = self.get_coeff_from_LC(m,c)
                nVar = len(m.getVars())
                Q = coo_matrix(np.zeros((nVar,nVar)))
            if cSense=='>':
                Q = -Q
                p = [-e for e in p]
                b = -b
                cSense = '<'
            Qs.append(Q)
            ps.append(np.array(p))
            bs.append(b)

        # get bounds
        lbs = []
        ubs = []
        for va in m.getVars():
            lbs.append(va.LB)
            ubs.append(va.UB)


        bs = np.array(bs)
        lbs = np.array(lbs)
        ubs = np.array(ubs)


        return Qs,ps,bs,lbs,ubs



class QCQPHyperGraph:
    def __init__(self,qcqp):
        self.qcqp = qcqp

        self.variable_features = []
        self.constraint_features = []
        self.quad_edge_to_var = []
        self.quad_edge_to_cons = []
        self.linear_edge_to_var = []
        self.linear_edge_to_cons = []
        self.quad_edge_features = []
        self.linear_edge_features = []

        self.variable_node_indicator = 100001
        self.constraint_node_indicator = 100002
        self.objective_node_indicator = 100003
        self.quad_edge_indicator = 100004
        self.linear_edge_indicator = 100005


        self.nVar = 0
        self.nCons = 0
        self.nQuadEdges = 0
        self.nLinearEdges = 0


        self.extract_features()


    def extract_features(self):
        Qs, ps, bs, lbs, ubs = self.qcqp.Qs, self.qcqp.ps, self.qcqp.bs, self.qcqp.lbs, self.qcqp.ubs
        nVar = self.qcqp.nVar
        nCons = self.qcqp.nCons
        self.nVar= nVar
        self.nCons = nCons


        self.variable_features = np.stack([np.ones(nVar)*self.variable_node_indicator,lbs,ubs],axis = -1)

        self.constraint_features = np.stack([
            np.ones(nCons+1)*self.constraint_node_indicator,
            bs
        ],
            axis = -1
        )
        # objective node
        self.constraint_features[0,0] = self.objective_node_indicator*1

        # hyper egdes
        # Q
        quad_edge_to_var = []
        quad_edge_to_cons = []
        quad_coefs = []
        for k,Q in enumerate(Qs):
            data = Q.data
            colInds = Q.col
            rowInds = Q.row
            nNonzero = len(data)

            for i in range(nNonzero):

                v = data[i]
                r = rowInds[i]
                c = colInds[i]

                if r==c:
                    quad_edge_to_var.append([len(quad_coefs),r]) # edgeInd -> variable node ind
                    quad_edge_to_cons.append([len(quad_coefs),k]) # edgeInd -> constraint node ind
                    quad_coefs.append(v)
                else:
                    quad_edge_to_var.append([len(quad_coefs), r])  # edgeInd -> variable node ind 1
                    quad_edge_to_var.append([len(quad_coefs), c])  # edgeInd -> variable node ind 2
                    quad_edge_to_cons.append([len(quad_coefs), k])  # edgeInd -> constraint node ind
                    quad_coefs.append(v)

        self.quad_edge_to_var = np.array(quad_edge_to_var)
        self.quad_edge_to_cons = np.array(quad_edge_to_cons)
        self.quad_edge_features = np.stack(
            [np.ones(len(quad_coefs))*self.quad_edge_indicator,
             np.array(quad_coefs)],
            axis=-1
        )

        # p
        linear_edge_to_var = []
        linear_edge_to_cons = []
        linear_coefs = []
        for k,p in enumerate(ps):
            for i in range(len(p)):
                if p[i]==0:
                    continue

                linear_edge_to_var.append([len(linear_coefs),i]) # edgeInd -> variable node ind
                linear_edge_to_cons.append([len(linear_coefs),k]) # edgeInd -> constraint node ind
                linear_coefs.append(p[i])

        self.linear_edge_to_var = np.array(linear_edge_to_var)
        self.linear_edge_to_cons = np.array(linear_edge_to_cons)
        self.linear_edge_features = np.stack( [np.ones(len(linear_coefs))*self.linear_edge_indicator, np.array(linear_coefs)],axis=-1)


        self.nQuadEdges = self.quad_edge_features.shape[0]
        self.nLinearEdges = self.linear_edge_features.shape[0]

        # check
        # if len(self.linear_edge_to_var)>0 and self.linear_edge_to_var[:,1].max()!=self.nVar-1:
        #     raise ValueError
        # if len(self.linear_edge_to_cons)>0 and self.linear_edge_to_cons[:,1].max()!=self.nCons-1 + 1:
        #     raise ValueError
        # if len(self.quad_edge_to_var)>0 and self.quad_edge_to_var[:,1].max()!=self.nVar-1:
        #     raise ValueError
        # if len(self.quad_edge_to_cons)>0 and self.quad_edge_to_cons[:,1].max()!=self.nCons-1 + 1:
            # raise ValueError


class QCQPVertexColoredGraph:

    def __init__(self,qcqp):
        if isinstance(qcqp,QCQP):
            hqcqp = QCQPHyperGraph(qcqp)
        if isinstance(qcqp,str):
            hqcqp = QCQPHyperGraph(QCQP(qcqp))

        self.qcqp_hgraph = hqcqp

        self.convert()

    def convert(self):
        self.nVarNodes = self.qcqp_hgraph.nVar
        self.nConsNodes = self.qcqp_hgraph.nCons
        self.nQuadEdgeNodes = self.qcqp_hgraph.nQuadEdges
        self.nLinearEdgeNodes = self.qcqp_hgraph.nLinearEdges

        # merge nodes [var, cons, quad_edges, linear_edges]
        node_features = []
        node_features.append(self.qcqp_hgraph.variable_features)
        if self.qcqp_hgraph.constraint_features.size>0:
            node_features.append(np.pad(self.qcqp_hgraph.constraint_features,pad_width=((0,0),(0,1)),mode='constant'))
        if self.qcqp_hgraph.quad_edge_features.size>0:
            node_features.append(np.pad(self.qcqp_hgraph.quad_edge_features, pad_width=((0, 0), (0, 1)), mode='constant'))
        if self.qcqp_hgraph.linear_edge_features.size>0:
            node_features.append(np.pad(self.qcqp_hgraph.linear_edge_features,pad_width=((0,0),(0,1)),mode='constant'))
        self.node_features = np.concatenate(node_features,axis=0)

        # merge edges

        edges = []
        if self.qcqp_hgraph.quad_edge_to_var.size>0:
            edges.append(self.qcqp_hgraph.quad_edge_to_var + np.array([[self.nVarNodes+self.nConsNodes+1,0]]))
        if self.qcqp_hgraph.quad_edge_to_cons.size>0:
            edges.append(self.qcqp_hgraph.quad_edge_to_cons + np.array([[self.nVarNodes+self.nConsNodes + 1,self.nVarNodes]]))
        if self.qcqp_hgraph.linear_edge_to_var.size>0:
            edges.append(self.qcqp_hgraph.linear_edge_to_var + np.array([[self.nVarNodes+self.nConsNodes +1 +self.nQuadEdgeNodes,0]]))
        if self.qcqp_hgraph.linear_edge_to_cons.size>0:
            edges.append(self.qcqp_hgraph.linear_edge_to_cons + np.array([[self.nVarNodes+self.nConsNodes + 1 +self.nQuadEdgeNodes,self.nVarNodes]]))
        self.edges = np.concatenate(edges)

        # get node colors
        _,node_coloring = np.unique(self.node_features,axis=0,return_inverse=True)

        node_inds = np.array(list(range(node_coloring.shape[0])))

        inds_coloring = np.stack([node_inds,node_coloring],axis=-1).tolist()

        inds_coloring = np.array(sorted(inds_coloring,key=lambda x:x[1]))

        sorted_inds = inds_coloring[:,0]
        sorted_coloring = inds_coloring[:,1]
        split_inds = np.searchsorted(sorted_coloring,np.unique(sorted_coloring))
        partition = np.split(sorted_inds,split_inds[1:])
        partition = [set(par.tolist()) for par in partition]
        self.node_coloring = node_coloring
        self.partition = partition

        self.nNodes = self.node_features.shape[0]
        self.nEdges = self.edges.shape[0]




if __name__ == '__main__':

    inspath = 'example.lp'
    # inspath = 'QPLib/QPLIB_1055.lp'
    #
    # ins = QCQP(inspath)
    # hgraph = QCQPHyperGraph(ins)
    graph = QCQPVertexColoredGraph(inspath)
    print('done')