"""Reconstruct reference groups and audit source coverage; no damage evaluation."""
import ast, csv, json, pathlib, collections, xml.etree.ElementTree as ET, argparse, hashlib
DOMAINS=("products","companies","music","papers")
SOURCE_NAMES={"products":["products_1","products_2","products_3","products_4"],"companies":["forbes","dbpedia","fullcontact"],"music":["musicbrainz","discogs","lastfm"],"papers":["dblp","crossref","open_alex"]}
GRADE={"products": "brand product_type model model_number chipset_name vram_gb storage_gb read_speed_mb_s write_speed_mb_s bus_type interface_type length_mm height_mm width_mm weight_g storage_connection_type memory_type color form_factor".split(),"companies":"name revenue assets keypeople founded country city industry".split(),"music":"name artist duration release-date release-country label tracks genre".split(),"papers":"type title authors publication_year journal volume issue first_page last_page referenced_works_count cited_by_count".split()}
MOVED={"products":"products_3","companies":"fullcontact","music":"discogs","papers":"crossref"}
def source(d,x):
    if d=="products":return "_".join(x.split("_")[:2])
    if d=="companies":
        if x.startswith("http://www.forbes.com/"):return "forbes"
        if x.startswith("http://dbpedia.org/"):return "dbpedia"
        if x.startswith("fullcontact_"):return "fullcontact"
    if d=="music":
        return {"mbrainz":"musicbrainz","discogs":"discogs","lastFM":"lastfm"}[x.split("_")[0]]
    if d=="papers":return x.rsplit("-",1)[0]
    raise ValueError((d,x))
def load_gold(root,d):
    b=root/"use cases"/d/"base/input"
    groups={}; gold={}
    if d=="products":
        for row in csv.DictReader((b/"fusion/fusion_test_set.csv").open()):
            m=row.pop("source_ids").split(","); assert m[0] not in groups
            groups[m[0]]=set(m); gold[m[0]]=row
    elif d=="papers":
        for row in map(json.loads,(b/"fusion/fusion_test.jsonl").open()):
            m=row.pop("source_ids");assert m[0] not in groups
            groups[m[0]]=set(m);gold[m[0]]=row
    else:
        for row in ET.parse(b/"fusion/test_set.xml").getroot():
            anchor=row.findtext("id");assert anchor not in groups
            m={anchor}
            for child in row.iter():
                m.update(x for x in child.get("provenance","").split("+") if x)
            groups[anchor]=m
            # Mirror the pinned fusion_gold.py XML duplicate-tag rule: the last
            # nonempty scalar is NOT generally selected; only rescue a unique
            # nonempty occurrence when the last is empty.
            texts=collections.defaultdict(list); nested={}
            for child in row:
                if child.tag=="id":continue
                texts[child.tag].append(child.text)
                if len(child):nested[child.tag]="|".join((v.text or "").strip() for v in child if (v.text or "").strip()) or None
            def coerce(text):
                if text is None or not text.strip():return None
                s=text.strip()
                if s.startswith("[") and s.endswith("]"):
                    try:
                        v=ast.literal_eval(s)
                        if isinstance(v,list):return v
                    except (ValueError,SyntaxError):pass
                return s
            gold[anchor]={}
            for tag,occ in texts.items():
                val=coerce(occ[-1])
                if val is None and len(occ)>1:
                    present=[t.strip() for t in occ if t and t.strip()]
                    if len(present)==1:val=coerce(present[0])
                if val is None:val=nested.get(tag)
                gold[anchor][tag]=val
    return groups,gold
def positive_groups(root,d,anchors):
    p=root/"use cases"/d/"base/input/entitymatching"
    names={"companies":["forbes_2_dbpedia_all.csv","forbes_2_fullcontact_all.csv"],"music":["musicbrainz_2_discogs.csv","musicbrainz_2_lastfm.csv"]}[d]
    groups={a:{a} for a in anchors}
    for file in names:
        for row in csv.reader((p/file).open()):
            if len(row)==3 and row[2].casefold() in {"1","true"} and row[0] in groups:groups[row[0]].add(row[1])
    return groups
def duplicates(g):
    back=collections.defaultdict(list)
    for a,m in g.items():
        for x in m:back[x].append(a)
    return {x:sorted(a) for x,a in back.items() if len(a)>1}
def nonempty(v):return v is not None and (len(v)>0 if isinstance(v,list) else str(v).strip() not in {"","nan","None","[]"}) 
def metric_summary(d,g,gold):
    comps=collections.Counter(tuple(sorted(source(d,x) for x in m)) for m in g.values())
    elig={c:n for c,n in comps.items() if c.count(MOVED[d])==1 and len(c)>1}
    return {"entities":len(g),"records":sum(map(len,g.values())),"anchor_leaf_edges":sum(len(m)-1 for m in g.values()),"all_pairs_edges":sum(len(m)*(len(m)-1)//2 for m in g.values()),"gradeable_cells":sum(nonempty(gold[a].get(attr)) for a in g for attr in GRADE[d]),"compositions":{"|".join(c):n for c,n in sorted(comps.items())},"eligible_compositions":{"|".join(c):n for c,n in sorted(elig.items())},"largest_eligible":max(elig.values(),default=0),"duplicates":duplicates(g)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("root",type=pathlib.Path);ap.add_argument("out",type=pathlib.Path);ap.add_argument("--slice-dir",type=pathlib.Path);args=ap.parse_args()
    root=args.root;out=args.out;out.mkdir(parents=True,exist_ok=True)
    groups={};summaries={};source_checks=[];differences=[]
    for d in DOMAINS:
        prov,gold=load_gold(root,d)
        if d=="companies":
            full=positive_groups(root,d,prov);dups=duplicates(full);exclude={a for aa in dups.values() for a in aa}
            assert len(exclude)==4
            primary={a:m for a,m in full.items() if a not in exclude}
            groups[d]=primary;summaries[d]={"primary":metric_summary(d,primary,gold),"excluded_anchors":sorted(exclude),"duplicate_members":dups,"provenance_not_in_positive_labels":{a:sorted(prov[a]-full[a]) for a in prov if prov[a]-full[a]}}
        elif d=="music":
            full=positive_groups(root,d,prov)
            assert all(prov[a]<=full[a] for a in prov)
            groups[d]=prov;groups["music_positive_expanded"]=full
            summaries[d]={"primary":metric_summary(d,prov,gold),"expanded":metric_summary(d,full,gold)}
            differences=[{"anchor":a,"additional_positive_ids":sorted(full[a]-prov[a])} for a in sorted(prov) if full[a]-prov[a]]
        else:
            groups[d]=prov;summaries[d]={"primary":metric_summary(d,prov,gold)}
        domain_groups=[groups[d]]+([groups["music_positive_expanded"]] if d=="music" else [])
        needed=set().union(*(m for gr in domain_groups for m in gr.values()))
        for s in SOURCE_NAMES[d]:
            p=root/"use cases"/d/"base/output/normalization"/(s+".csv")
            if not p.exists():p=p.with_name(s+".selected.csv")
            with p.open(newline="") as fh:
                reader=csv.DictReader(fh);fields=reader.fieldnames;rows=list(reader)
            assert all(None not in row and None not in row.values() for row in rows),p
            def canonical(row):
                x=row["id"];return (s+"_"+x) if d=="products" and not x.startswith(s+"_") else x
            wanted={x for x in needed if source(d,x)==s}
            selected=[row for row in rows if canonical(row) in wanted]
            cnt=collections.Counter(canonical(row) for row in selected)
            missing=sorted(wanted-set(cnt));dup=sorted(x for x,n in cnt.items() if n!=1)
            source_checks.append({"domain":d,"source":s,"input_file":p.name,"rows_read":len(rows),"required":len(wanted),"resolved":len(cnt),"missing":missing,"duplicate_ids":dup,"read_file_sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
            assert not missing and not dup,(d,s,missing,dup)
            if args.slice_dir:
                dest=args.slice_dir/"use cases"/d/"base/output/normalization"/(s+".selected.csv")
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("w",newline="",encoding="utf8") as fh:
                    w=csv.DictWriter(fh,fieldnames=fields);w.writeheader();w.writerows(selected)
    expected={"products":(100,367,72,836),"companies":(96,244,52,584),"music":(100,206,80,726),"papers":(100,300,100,922)}
    for d,exp in expected.items():
        q=summaries[d]["primary"]
        assert tuple(q[k] for k in ("entities","records","largest_eligible","gradeable_cells"))==exp,(d,q,exp)
        assert not q["duplicates"]
    assert summaries["music"]["expanded"]["records"]==242
    assert len(differences)==36
    report={"population_audit":summaries,"source_checks":source_checks,"music_additional_correspondences":differences,"scope":"Membership and grade-mask counts only; no fusion-accuracy or DCI reproduction."}
    (out/"population_audit.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"membership.json").write_text(json.dumps({d:{a:sorted(m) for a,m in sorted(g.items())} for d,g in groups.items()},indent=2)+"\n")
    print("PASS",sum(c["resolved"] for c in source_checks),"distinct source records across all study populations")
    for d,x in summaries.items():print(d,x["primary"]); 
    print("music expanded",summaries["music"]["expanded"])
if __name__=="__main__":main()
