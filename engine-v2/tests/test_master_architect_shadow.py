import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import master_architect_shadow as ma
def test_authority():
    assert ma.authority_tier("Bangladesh Bank")[1] == 1.0
    assert ma.authority_tier("Prothom Alo English")[1] == 0.85
    assert ma.authority_tier("Bing News: x")[1] == 0.40
    assert ma.authority_tier("Unknown Weekly")[1] == 0.65
def test_dedupe():
    s=[{"id":"A","headline":"Stipends for 1 crore students launch 30 December","summary":"Nearly 1 crore students get stipends launch 30 December"},
       {"id":"B","headline":"PM launches stipends for nearly 1 crore students 30 Dec","summary":"Stipends for nearly 1 crore students launch 30 December"},
       {"id":"C","headline":"Remittances rise","summary":"Remittance inflow grew strongly in November"}]
    p=ma.duplicate_pairs(s,0.30); assert p and p[0]["a"]=="A"
def test_power():
    s=[{"headline":"H","summary":"The constitution protects legislation and enforcement of resolution."}]
    w=[p["word"] for p in ma.power_words(s)]
    assert "constitution" in w and "bangladesh" not in w
def test_density_clickbait():
    a={"headline":"Shocking secret viral","summary":"You won't believe this amazing secret"}
    b={"headline":"Exports rise 9.25%","summary":"Exports rose 9.25 percent to 4.61 billion dollars in November, Bangladesh Bank said.","key_facts":[1,2]}
    assert ma.density_score(b) > ma.density_score(a)
def test_srs_graph():
    assert ma.srs_interval_days(0,0)==1 and ma.srs_interval_days(5,2) is None
    g=ma.build_graph({"S1":["BD-GOV"]},[{"node_id":"BD-GOV"}])
    assert g["weak_nodes"]["BD-GOV"]==1
    sim=ma.simulate_learner(); assert sim["curve_reviews"]>0
if __name__=="__main__":
    for n,f in sorted(globals().items()):
        if n.startswith("test_"): f(); print("PASS",n)
    print("ALL PASS")
