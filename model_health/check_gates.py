"""Evaluate preflight thresholds against one completed run. Exit 2 means a gate failed."""
import json
from pathlib import Path
import sys

def main(directory):
    def read(name):
        return json.loads((directory/name).read_text(encoding="utf8"))
    data=read("integrity.json"); tr=read("training.json"); pr=read("provenance.json")
    cli=read("cli/check.json"); profile=read("profile.json"); live=read("external_checks.json")
    inf=read("inference.json"); stress=read("stress.json")
    def verdict(predicate):
        return "PASS" if predicate else "FAIL"
    gates={}
    gates["schema_and_ids"]=verdict(not data["structural_issues"] and data["duplicate_export_ids"]==0 and data["label_conflicts"]==0 and all(data["manifest_match"].values()))
    gates["split_and_train_only_provenance"]=verdict(data["normalized_cross"]==data["family_cross"]==0 and pr["connector_train_only_reconstruction"] and all(r["exact_indices"] and r["max_idf_delta"]==0 for r in pr["vocabulary"].values()))
    gates["loss_gradients_stability"]=verdict(tr["finite"] and tr["row_sum_error"]<1e-6 and tr["forward_error"]<1e-6 and tr["fd_error"]<1e-6 and tr["one_step_norm"]>0 and tr["one_step_loss"]<tr["zero_loss"] and all(v=="rejected ValueError" for v in stress["invalid"].values()))
    shuffled=max(t["f1"] for t in tr["shuffled"])
    gates["learns_signal"]=verdict(tr["tiny"]["acc"]>=.99 and shuffled<.25 and tr["metrics"]["f1"]>max(shuffled,tr["majority"]["f1"])+.15)
    gates["class_coverage"]=verdict(set(tr["pred_counts"])==set(tr["labels"]) and min(tr["per_class"][c]["recall"] for c in tr["labels"])>=.5)
    seeds=[s["f1"] for s in tr["seeds"]]
    gates["solver_and_seeds"]=verdict(tr["n_iter"]<tr["params"]["max_iter"] and not tr["warnings"] and max(seeds)-min(seeds)<=.02)
    gates["checkpoint_and_cli"]=verdict(tr["reload_labels_equal"] and tr["reload_delta"]<=1e-7 and cli["match"] and cli["hash_matches"] and cli["exit_code"]==0)
    gates["single_inference_parity"]=verdict(all(r["independent_probability_error"]<=1e-7 for r in live["probes"]))
    cmp=live["all12_comparison"]
    gates["comparison_parity"]=verdict(len(cmp)==12 and all(r["category_equal"] and r["word_list_equal"] and r["kind_equal"] and r["max_score_diff"]<=1e-7 for r in cmp))
    multi=inf["multi"]
    gates["ordered_multi_validation"]=verdict(all(r["ordered"]["correct"]/r["ordered"]["n"]>=.9 for r in multi.values()))
    gates["authentic_generalization"]="NOT TESTED"
    gates["full_scale_resource_budget"]="NOT TESTED"
    gates["source_artifact_guard"]=verdict(profile["hashes_unchanged"])
    print(json.dumps(gates,indent=2))
    return 2 if "FAIL" in gates.values() else 0

if __name__=="__main__":
    sys.exit(main(Path(sys.argv[1])))

