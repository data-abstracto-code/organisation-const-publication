from schema import transitions
def branches(g,reach):
    q=g['q']; ed=transitions(g)
    return {'out':[sum(i==s for i,j in ed) for s in range(len(reach))],'in':[sum(j==s for i,j in ed) for s in range(len(reach))],
            'copresent':[[len({v%q for v in [s]+ts if v//q==i}) for i in range(g['n'])] for s,ts in enumerate(reach)]}
