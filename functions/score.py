"""Build features from the stored forecast, apply model + PIN shift, write Risk items."""
import paala_common as pc


def handler(event, context=None):
    night = (event or {}).get("night") or pc.current_night()
    fc = pc.s3_get_json(f"forecasts/{night}.json")
    if fc is None:
        raise RuntimeError(f"no forecast for {night}")
    # a replayed past night uses the model that never saw that winter, so its risk is out-of-sample
    model = (pc.s3_get_json("model/model_replay.json") if fc.get("source") == "replay" else None) or pc.load_model()
    cal = pc.load_calibration()
    pins, tbl, scored, skipped = pc.pin_map(), pc.table("risk"), 0, []
    for pin, hourly in fc["locations"].items():
        feats = pc.night_features(hourly, night, pins[pin]["elevation_m"]) if pin in pins else None
        if feats is None:
            skipped.append(pin)
            continue
        p_model = pc.predict(model, feats)
        shift = pc.pin_shift(cal, pin)
        tbl.put_item(Item=pc.dec(dict(pincode=pin, night=night, p_model=p_model,
                                      p_final=pc.apply_shift(p_model, shift), shift=shift, features=feats,
                                      model_version=model["version"],
                                      source="replay" if fc.get("source") == "replay" else "live")))
        scored += 1
    return {"night": night, "scored": scored, "skipped": skipped}
