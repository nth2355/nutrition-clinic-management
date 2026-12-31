import {
  createContext,
  useContext,
  useId,
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type FormEvent,
} from "react";
import { apiRequest, ApiError } from "@/services/api/client";
import { Button, Empty, FormField, Modal, field } from "@/shared/components/ui";
export const request = <T,>(path: string) => apiRequest<T>("/clinic" + path);
export const write = <T,>(method: string, path: string, body: unknown) =>
  apiRequest<T>("/clinic" + path, { method, body: JSON.stringify(body) });
export const value = (f: FormData, k: string) => String(f.get(k) || "");
export const localDay = () =>
  new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
export function useData<T>(path: string | null, revision = 0, missing = false) {
  const [state, set] = useState<{
    path: string | null;
    revision: number;
    data: T | null;
    error: string;
    loading: boolean;
  }>({ path: null, revision: -1, data: null, error: "", loading: true });
  useEffect(() => {
    let live = true;
    set({ path, revision, data: null, error: "", loading: !!path });
    if (path)
      request<T>(path)
        .then((data) => {
          if (live) set({ path, revision, data, error: "", loading: false });
        })
        .catch((e) => {
          if (live)
            set({
              path,
              revision,
              data: null,
              error:
                missing && e instanceof ApiError && e.status === 404
                  ? ""
                  : e instanceof ApiError && e.status === 403
                    ? "Bạn không có quyền truy cập dữ liệu này."
                    : e.message,
              loading: false,
            });
        });
    return () => {
      live = false;
    };
  }, [path, revision, missing]);
  return state.path === path && state.revision === revision
    ? state
    : { data: null, error: "", loading: !!path };
}
export function State({
  loading,
  error,
  retry,
}: {
  loading: boolean;
  error: string;
  retry: () => void;
}) {
  return loading ? (
    <p role="status">Đang tải dữ liệu…</p>
  ) : error ? (
    <div role="alert" className="grid gap-2 text-red-700">
      <p>{error}</p>
      <Button onClick={retry}>Thử lại</Button>
    </div>
  ) : null;
}
const ValidationContext = createContext<string[]>([]);
export function Input({
  label,
  name,
  initial = "",
  type = "text",
  required = true,
  area = false,
  maxLength = 10000,
}: {
  label: string;
  name: string;
  initial?: string | number;
  type?: string;
  required?: boolean;
  area?: boolean;
  maxLength?: number;
}) {
  const invalid = useContext(ValidationContext).includes(name),
    id = useId();
  const attributes = {
    id,
    "aria-label": label,
    "aria-invalid": invalid || undefined,
    "aria-describedby": invalid ? id + "-error" : undefined,
  };
  return (
    <FormField label={label}>
      {area ? (
        <textarea
          {...attributes}
          className={field}
          name={name}
          defaultValue={initial}
          required={required}
          maxLength={maxLength}
          rows={3}
        />
      ) : (
        <input
          {...attributes}
          className={field}
          name={name}
          defaultValue={initial}
          type={type}
          required={required}
          maxLength={maxLength}
          step={type === "number" ? "0.01" : undefined}
        />
      )}
      {invalid && (
        <span id={id + "-error"} className="text-sm text-red-700">
          Kiểm tra lại {label.toLowerCase()}.
        </span>
      )}
    </FormField>
  );
}

export type Edit = {
  title: string;
  content: ReactNode;
  submit: (f: FormData) => Promise<unknown>;
  saveLabel?: string;
};
export function Editor({
  edit,
  close,
  saved,
}: {
  edit: Edit;
  close: () => void;
  saved: () => void;
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const errorRef = useRef<HTMLDivElement>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const [invalid, setInvalid] = useState<string[]>([]);
  useEffect(() => {
    if (error) errorRef.current?.focus();
  }, [error]);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    setInvalid([]);
    try {
      await edit.submit(f);
      saved();
      close();
    } catch (e) {
      if (e instanceof ApiError && e.status === 422) {
        setInvalid([...new Set(e.fields.map((x) => x.split(".").at(-1)!))]);
        setError("Vui lòng kiểm tra các trường chưa hợp lệ.");
      } else setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      title={edit.title}
      onClose={() => {
        if (!busy) close();
      }}
    >
      <form ref={formRef} onSubmit={(e) => void submit(e)} className="grid gap-4">
        {error && (
          <div
            role="alert"
            tabIndex={-1}
            ref={errorRef}
            className="rounded-lg border border-red-200 p-3 text-red-700"
          >
            {error}
            {invalid.map((name) => (
              <Button
                key={name}
                onClick={() =>
                  formRef.current
                    ?.querySelector<HTMLElement>('[name="' + CSS.escape(name) + '"]')
                    ?.focus()
                }
              >
                Kiểm tra trường:{" "}
                {formRef.current
                  ?.querySelector('[name="' + CSS.escape(name) + '"]')
                  ?.getAttribute("aria-label") || name}
              </Button>
            ))}
            <p>
              Dữ liệu nhập vẫn được giữ. Nếu phiên bản đã thay đổi, đóng biểu mẫu và tải lại để đối
              chiếu.
            </p>
          </div>
        )}
        <ValidationContext.Provider value={invalid}>
          <fieldset disabled={busy} className="grid min-w-0 gap-4">
            {edit.content}
          </fieldset>
        </ValidationContext.Provider>
        <div className="flex justify-end gap-2">
          <Button disabled={busy} onClick={close}>
            Hủy
          </Button>
          <Button disabled={busy} kind="primary" type="submit">
            {busy ? "Đang lưu…" : edit.saveLabel || "Lưu"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
export function Select({
  label,
  name,
  items,
  initial = "",
  required = true,
  onChange,
}: {
  label: string;
  name: string;
  items: { id: string; name: string }[];
  initial?: string;
  required?: boolean;
  onChange?: (v: string) => void;
}) {
  const invalid = useContext(ValidationContext).includes(name),
    id = useId();
  const [chosen, setChosen] = useState(initial);
  useEffect(() => setChosen(initial), [initial]);
  return (
    <FormField label={label}>
      <select
        id={id}
        aria-invalid={invalid || undefined}
        aria-describedby={invalid ? id + "-error" : undefined}
        aria-label={label}
        className={field}
        name={name}
        value={chosen}
        required={required}
        onChange={(e) => {
          setChosen(e.target.value);
          onChange?.(e.target.value);
        }}
      >
        <option value="">Chọn…</option>
        {items.map((x) => (
          <option key={x.id} value={x.id}>
            {x.name}
          </option>
        ))}
      </select>
      {invalid && (
        <span id={id + "-error"} className="text-sm text-red-700">
          Kiểm tra lại {label.toLowerCase()}.
        </span>
      )}
    </FormField>
  );
}
export function DataEmpty() {
  return (
    <Empty
      title="Chưa có dữ liệu"
      detail="Dữ liệu sẽ hiển thị khi có hồ sơ trong phạm vi được phân công."
    />
  );
}
