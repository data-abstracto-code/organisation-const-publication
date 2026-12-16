def classify(a,b,same_state,cyclic,order):
    if a==b:
        if same_state:return 'Selbstrueckkehr' if cyclic else 'kein positiver Selbstweg'
        return 'wechselseitig'
    if b in order[a]:return 'nur vorwaerts'
    if a in order[b]:return 'nur rueckwaerts'
    return 'unvergleichbar'
