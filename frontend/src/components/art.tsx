import { createElement, type ReactElement } from "react";

// Drawings used wherever a place has no photo (or its photo does not load).

const Tree = ({ x, y, s = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M-3 0C-1-12-5-18-2-30L3-30C2-18 5-12 4 0Z" fill="#5B4636" />
    <ellipse cy="-42" rx="25" ry="18" fill="#6F7F45" />
    <ellipse cx="9" cy="-36" rx="17" ry="12" fill="#4C5A26" />
    <ellipse cx="-9" cy="-48" rx="13" ry="8" fill="#92A066" />
  </g>
);

const Sky = ({ color = "#BFDCEA" }) => <rect width="300" height="200" fill={color} />;
const Ground = ({ color = "#DCD3C2", y = 160 }) => <rect y={y} width="300" height={200 - y} fill={color} />;
const Arch = ({ x, y, w = 16, h = 30, color = "#5E4A3E" }) => (
  <path d={`M${x} ${y}v${-(h - w / 2)}a${w / 2} ${w / 2} 0 0 1 ${w} 0v${h - w / 2}z`} fill={color} />
);

const Terraces = () => (
  <>
    <Sky />
    <path d="M0 96C60 70 120 80 180 72S270 74 300 82V200H0Z" fill="#B4C4B4" />
    <path d="M0 116C80 96 160 112 300 92V200H0Z" fill="#94A877" />
    <path d="M0 136C90 116 190 138 300 112V121C190 147 90 126 0 146Z" fill="#E3DBCB" />
    <path d="M0 146C90 126 190 147 300 121V200H0Z" fill="#7F9458" />
    <path d="M0 168C110 146 200 170 300 142V154C200 182 110 158 0 180Z" fill="#D6CCB8" />
    <path d="M0 180C110 158 200 182 300 154V200H0Z" fill="#6B8046" />
    <Tree x={62} y={142} s={0.6} />
    <Tree x={232} y={130} s={0.62} />
    <Tree x={146} y={176} s={0.85} />
    <Tree x={270} y={186} s={0.9} />
    <Tree x={28} y={196} s={0.9} />
  </>
);

const Dome = () => (
  <>
    <Sky />
    <Ground y={158} />
    <path d="M108 92C108 34 192 34 192 92Z" fill="#D9A62E" />
    <path d="M150 48C182 48 192 70 192 92H160C168 78 164 62 150 48Z" fill="#B98617" />
    <rect x="148.500" y="30" width="3" height="19" fill="#B98617" />
    <rect x="108" y="92" width="84" height="14" fill="#2F6F8F" />
    <path d="M84 106H216V162H84Z" fill="#3F89A8" />
    <path d="M176 106H216V162H176Z" fill="#2F6F8F" />
    {[96, 122, 148, 186].map((x) => (
      <Arch key={x} x={x} y={162} w={16} h={34} color="#F2EEE4" />
    ))}
  </>
);

const Palms = () => (
  <>
    <Sky color="#F0D9B0" />
    <path d="M0 132C70 96 160 118 300 92V200H0Z" fill="#CFA56B" />
    <path d="M0 162C100 138 190 164 300 140V200H0Z" fill="#B28650" />
    {[
      [150, 168, 1],
      [222, 158, 0.68],
      [84, 156, 0.6],
    ].map(([x, y, s]) => (
      <g key={x} transform={`translate(${x} ${y}) scale(${s})`}>
        <path d="M-5 0C-1-32-9-56-1-88L7-88C1-56 9-32 7 0Z" fill="#6B4A32" />
        <path
          d="M3-88C-19-112-43-108-57-88-35-98-15-96 3-88ZM3-88C25-112 49-108 63-88 41-98 21-96 3-88ZM3-88C-23-92-41-76-45-52-29-72-13-82 3-88ZM3-88C29-92 47-76 51-52 35-72 19-82 3-88ZM3-88C-3-112 3-128 19-136 17-118 13-102 3-88Z"
          fill="#4C5A26"
        />
      </g>
    ))}
  </>
);

const Church = () => (
  <>
    <Sky />
    <Ground y={164} />
    <path d="M70 84L118 58 166 84V166H70Z" fill="#E2D6BE" />
    <path d="M62 86L118 54 174 86 170 92 118 63 66 92Z" fill="#A8553F" />
    <path d="M178 62H222V166H178Z" fill="#CDBD9E" />
    <path d="M174 62L200 34 226 62Z" fill="#A8553F" />
    <path d="M198.500 12h3v8h7v3h-7v13h-3V23h-7v-3h7z" fill="#5E4A3E" />
    <Arch x={107} y={166} w={22} h={42} />
    <Arch x={191} y={100} w={18} h={26} />
    <circle cx="118" cy="96" r="8" fill="#3F89A8" />
  </>
);

const Mosque = () => (
  <>
    <Sky color="#CFE0E3" />
    <Ground y={164} />
    <path d="M70 92H214V166H70Z" fill="#DCCBAA" />
    <path d="M70 92H214V100H70Z" fill="#C2AD86" />
    <path d="M108 92C108 56 176 56 176 92Z" fill="#7C8F6B" />
    <path d="M226 44H246V166H226Z" fill="#CDB98F" />
    <path d="M222 66H250V73H222Z" fill="#A9936A" />
    <path d="M226 44C226 24 246 24 246 44Z" fill="#7C8F6B" />
    {[84, 112, 140, 168].map((x) => (
      <Arch key={x} x={x} y={166} w={20} h={44} />
    ))}
    <Arch x={194} y={140} w={10} h={18} />
  </>
);

const Columns = () => (
  <>
    <Sky color="#F3DFC1" />
    <path d="M0 128C80 98 210 104 300 120V200H0Z" fill="#C9AE82" />
    <Ground y={166} color="#B7986A" />
    {[
      [62, 58],
      [102, 58],
      [142, 58],
      [196, 104],
      [236, 84],
    ].map(([x, top]) => (
      <g key={x}>
        <path d={`M${x} ${top + 10}h18V166h-18z`} fill="#EFE4CD" />
        <path d={`M${x + 12} ${top + 10}h6V166h-6z`} fill="#D3C19E" />
        <path d={`M${x - 5} ${top}h28v10h-28zM${x - 4} 160h26v8h-26z`} fill="#D9C8A6" />
      </g>
    ))}
    <path d="M52 44H170V58H52Z" fill="#E4D5B6" />
    <path d="M52 54H170V58H52Z" fill="#C4AF88" />
  </>
);

const Fortress = () => (
  <>
    <Sky color="#F1E1C8" />
    <path d="M0 150C70 128 220 128 300 148V200H0Z" fill="#B7B083" />
    <path d="M28 178L112 70H188L272 178Z" fill="#C6A672" />
    <path d="M188 70L272 178H206C200 140 176 104 168 70Z" fill="#A98755" />
    <path d="M112 70V54H122V62H132V54H142V62H158V54H168V62H178V54H188V70Z" fill="#8F6F45" />
    <Ground y={176} color="#94A877" />
    <Tree x={44} y={190} s={0.6} />
    <Tree x={258} y={194} s={0.7} />
  </>
);

const Museum = () => (
  <>
    <Sky />
    <path d="M0 124C90 96 200 104 300 86V200H0Z" fill="#94A877" />
    <path d="M44 142L104 84 134 104 178 70 262 124V150H44Z" fill="#EFE9DC" />
    <path d="M104 84L134 104 128 150H92ZM178 70L262 124V150H190Z" fill="#D5CBB8" />
    <path d="M58 134L98 96 90 142H56ZM146 106L172 84 180 142H142Z" fill="#3F6F86" />
    <path d="M0 150C100 140 200 156 300 144V200H0Z" fill="#7F9458" />
    <Tree x={36} y={184} s={0.7} />
    <Tree x={270} y={182} s={0.8} />
  </>
);

const Town = () => (
  <>
    <Sky />
    <path d="M0 98C60 52 120 46 160 74S250 50 300 84V200H0Z" fill="#A9BA95" />
    {[
      [18, 96, 50, "#E4D8C0"],
      [64, 78, 46, "#D3C3A3"],
      [106, 102, 54, "#EADFC9"],
      [156, 84, 48, "#D8C8A8"],
      [200, 104, 42, "#E4D8C0"],
      [238, 88, 46, "#CDBD9B"],
    ].map(([x, y, w, color]: any[]) => (
      <g key={x}>
        <path d={`M${x} ${y}h${w}V176h${-w}z`} fill={color} />
        <path d={`M${x + 6} ${y}a${w / 2 - 6} 15 0 0 1 ${w - 12} 0z`} fill={color} />
        <Arch x={x + 8} y={y + 38} w={10} h={18} />
        <Arch x={x + w - 20} y={y + 38} w={10} h={18} />
      </g>
    ))}
    <Ground y={170} color="#C9BDA6" />
    <Arch x={122} y={170} w={24} h={34} color="#8F1D2C" />
  </>
);

const House = () => (
  <>
    <Sky />
    <path d="M0 126C90 94 210 112 300 92V200H0Z" fill="#94A877" />
    <Ground y={168} color="#C9BDA6" />
    <path d="M74 84H226V170H74Z" fill="#E6DAC2" />
    <path d="M66 76H234V86H66Z" fill="#BFAE8C" />
    <path d="M190 86H226V170H190Z" fill="#D2C2A2" />
    <Arch x={136} y={170} w={28} h={52} color="#8F1D2C" />
    <Arch x={92} y={136} w={20} h={34} color="#3F6F86" />
    <Arch x={194} y={136} w={20} h={34} color="#3F6F86" />
    <Tree x={42} y={182} s={0.95} />
    <Tree x={262} y={186} s={0.95} />
  </>
);

const Room = () => (
  <>
    <rect width="300" height="200" fill="#EFE7D8" />
    <Ground y={152} color="#B98F63" />
    <Arch x={118} y={96} w={64} h={76} color="#BFDCEA" />
    <path d="M118 78C140 68 160 82 182 72V96H118Z" fill="#94A877" />
    <path d="M54 88H66V170H54ZM234 104H244V170H234Z" fill="#6B4A32" />
    <path d="M62 126H238V160H62Z" fill="#8F1D2C" />
    <path d="M62 126H112V142H62Z" fill="#FFFFFF" />
    <path d="M62 142H238V147H62Z" fill="#C9A3A9" />
  </>
);

// The first word found in the id chooses the drawing.
const SCENES: [RegExp, () => ReactElement][] = [
  [/^gh-|guesthouse/, House],
  [/^room/, Room],
  [/jerusalem/, Dome],
  [/nativity|church|bethlehem|burqin/, Church],
  [/battir/, Terraces],
  [/hisham|sebastia/, Columns],
  [/jericho|sultan/, Palms],
  [/herodion/, Fortress],
  [/ibrahimi|hebron/, Mosque],
  [/museum|art/, Museum],
  [/nablus/, Town],
];
const ANY = [Terraces, Town, Columns, Palms];

function sceneOf(id: string) {
  const found = SCENES.find(([words]) => words.test(id));
  return createElement(found ? found[1] : ANY[[...id].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % ANY.length]);
}

export default function Art({ id = "", className = "" }: { id?: any; className?: string }) {
  const scene = sceneOf(id);
  return (
    <svg aria-hidden="true" viewBox="0 0 300 200" preserveAspectRatio="xMidYMid slice" className={`block ${className}`}>
      {scene}
    </svg>
  );
}

/** The whole drawing in the middle of a wide banner; its edges are stretched to both sides, so nothing is cut off. */
export function WideArt({ id }: { id?: any }) {
  const scene = sceneOf(id);
  if (scene.type === Terraces) return <Landscape className="size-full" />;
  return (
    <div aria-hidden="true" dir="ltr" className="flex h-full justify-center overflow-hidden">
      <svg viewBox="0 0 1 200" preserveAspectRatio="none" className="h-full min-w-0 flex-1">
        {scene}
      </svg>
      <svg viewBox="0 0 300 200" className="relative -mx-px h-full shrink-0">
        {scene}
      </svg>
      <svg viewBox="299 0 1 200" preserveAspectRatio="none" className="h-full min-w-0 flex-1">
        {scene}
      </svg>
    </div>
  );
}

/** The wide olive terraces behind page titles. */
export function Landscape({ className = "" }: { className?: string }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 1280 400" preserveAspectRatio="xMidYMax slice" className={`block ${className}`}>
      <rect width="1280" height="400" fill="#BFDCEA" />
      <path d="M0 226C200 190 420 200 600 168C800 116 1000 130 1280 158V400H0Z" fill="#B4C4B4" />
      <path d="M0 252C260 232 480 226 680 206C900 168 1100 172 1280 196V400H0Z" fill="#94A877" />
      <path d="M0 282C300 262 600 268 860 236C1040 214 1180 218 1280 226V400H0Z" fill="#7F9458" />
      <path d="M0 282C300 262 600 268 860 236C1040 214 1180 218 1280 226V239C1180 231 1040 228 860 250C600 282 300 276 0 295Z" fill="#E3DBCB" />
      <path d="M0 326C320 300 640 318 920 280C1080 262 1200 266 1280 272V400H0Z" fill="#6B8046" />
      <path d="M0 326C320 300 640 318 920 280C1080 262 1200 266 1280 272V288C1200 282 1080 279 920 297C640 335 320 317 0 342Z" fill="#D6CCB8" />
      <path d="M0 372C340 344 700 366 980 346C1120 336 1220 338 1280 342V400H0Z" fill="#586C38" />
      <path d="M0 372C340 344 700 366 980 346C1120 336 1220 338 1280 342V361C1220 357 1120 355 980 365C700 385 340 363 0 391Z" fill="#C9BDA6" />
      {[
        [760, 226, 0.6],
        [1130, 222, 0.75],
        [520, 284, 0.85],
        [900, 276, 1.05],
        [1210, 268, 0.95],
        [660, 352, 1.5],
        [1050, 344, 1.6],
        [330, 350, 1.3],
      ].map(([x, y, s]) => (
        <Tree key={x} x={x} y={y} s={s} />
      ))}
    </svg>
  );
}
