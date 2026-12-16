from local_runtime import positive
def reference_classes(g):
    reached=positive(g)
    def value(x,y):
        if x==y:return 'Selbstrueckkehr' if y in reached[x] else 'kein positiver Selbstweg'
        forward=y in reached[x];back=x in reached[y]
        return {(True,True):'wechselseitig',(True,False):'nur vorwaerts',(False,True):'nur rueckwaerts',(False,False):'unvergleichbar'}[forward,back]
    return [[value(x,y) for y in range(len(reached))] for x in range(len(reached))]
