import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { Button, Disclaimer, ErrorNotice, List, Notice, PageHeader, Panel, Select } from "../../components/common/ui";
import { FarmCropPicker } from "../../components/forms/FarmCropPicker";
import { useAction } from "../../hooks/useApi";
import { api } from "../../services/api";
import { CROPS, type CropKey, type Result } from "../../types";

const MAX_MB = 8;

export default function Disease() {
  const [farmId, setFarmId] = useState("");
  const [crop, setCrop] = useState<CropKey | "">("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const onFarm = useCallback((id: string) => setFarmId(id), []);
  const { run, result: r, error, running, setResult } = useAction((fd: FormData) => api<Result>("/disease/predict", { method: "POST", body: fd }));

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  function pick(e: ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null;
    setResult(null);
    setFileError(null);
    if (!f) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(f.type)) return setFileError("Choose a JPEG, PNG or WebP photo.");
    if (f.size > MAX_MB * 1024 * 1024) return setFileError(`The photo is larger than ${MAX_MB} MB. Use a smaller photo.`);
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!file) return setFileError("Choose a photo first.");
    const fd = new FormData();
    fd.append("image", file);
    if (crop) fd.append("crop", crop);
    if (farmId) fd.append("farm_id", farmId);
    void run(fd);
  };

  return (
    <>
      <PageHeader title="Crop disease check" intro="Photograph a single leaf in daylight, filling most of the frame. AI-assisted: confirm worrying results with an extension officer." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel>
          <form onSubmit={submit} className="space-y-4">
            <FarmCropPicker farmId={farmId} crop="" onFarm={onFarm} />
            <Select label="Crop in the photo" value={crop} onChange={(e) => setCrop(e.target.value as CropKey)} hint="Helps the model. Beans are not supported by the current model.">
              <option value="">Not sure</option>
              {CROPS.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}
            </Select>
            <div>
              <label htmlFor="leaf" className="mb-1 block font-bold">Leaf photo</label>
              <input id="leaf" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={pick}
                aria-describedby="leaf-d" className="block w-full rounded-ctl border border-dashed border-ink-soft/50 bg-ground p-4 file:mr-4 file:min-h-11 file:rounded-ctl file:border-0 file:bg-leaf file:px-4 file:font-bold file:text-white" />
              <p id="leaf-d" className={`mt-1 text-sm ${fileError ? "text-danger" : "text-ink-soft"}`}>{fileError ?? `JPEG, PNG or WebP, up to ${MAX_MB} MB.`}</p>
            </div>
            {preview && <img src={preview} alt="Selected leaf" className="max-h-72 w-full rounded-panel border border-line object-contain" />}
            <Button type="submit" busy={running} disabled={!file}>Check this leaf</Button>
          </form>
        </Panel>

        <div className="space-y-4" aria-live="polite">
          <ErrorNotice error={error} />
          {r?.status === "model_unavailable" && (
            <Notice tone="caution" title="Disease checking isn't available yet">
              <p>{r.message}</p>
              <p className="mt-1">No result is shown rather than a guess. Ask an extension officer to look at the plant.</p>
            </Notice>
          )}
          {r?.status === "unsupported_crop" && <Notice tone="caution" title={r.message} />}
          {r?.status === "ok" && (
            <Panel>
              <p className="text-sm text-ink-soft">Most likely</p>
              <h2>{r.display_name}</h2>
              <p className="mt-1">Confidence: <strong>{Math.round(r.confidence * 100)}%</strong> ({r.confidence_level})</p>
              {(r.uncertain || r.out_of_scope) && <div className="mt-3"><Notice tone="caution" title={r.message} /></div>}
              {r.quality_issues?.length > 0 && <div className="mt-3"><Notice tone="caution" title="Photo quality"><List items={r.quality_issues} /></Notice></div>}
              <h3 className="mt-5 mb-2">Other possibilities</h3>
              <ul className="space-y-2">
                {r.top_predictions.map((p: Result) => (
                  <li key={p.class}>
                    <div className="flex justify-between gap-2"><span>{p.display_name}</span><span className="num">{Math.round(p.probability * 100)}%</span></div>
                    <div className="h-2 rounded-full bg-ground"><div className="h-full rounded-full bg-leaf" style={{ width: `${p.probability * 100}%` }} /></div>
                  </li>
                ))}
              </ul>
              {r.guidance?.summary && (
                <>
                  <h3 className="mt-5 mb-1">About this</h3>
                  <p>{r.guidance.summary}</p>
                  <h3 className="mt-4 mb-1">General steps</h3>
                  <List items={r.guidance.actions} />
                </>
              )}
              <p className="mt-4 text-sm text-ink-soft">Model {r.model?.name} {r.model?.version}</p>
            </Panel>
          )}
          {r?.disclaimer && <Notice title="Important">{r.disclaimer}</Notice>}
        </div>
      </div>
      <Disclaimer />
    </>
  );
}
