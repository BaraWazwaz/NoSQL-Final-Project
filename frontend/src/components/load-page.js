import { Loaded } from "./states";
import { Wrap } from "./ui";

/** Like Loaded, for pages that draw their own frame once the data is here. */
export default function LoadPage({ from, children }) {
  if (from.data) return children(from.data);
  return (
    <Wrap className="py-10">
      <Loaded from={from} />
    </Wrap>
  );
}
