import math
def percentile(values,p):
    return sorted(values)[max(0,math.ceil(p*len(values))-1)] if values else None
