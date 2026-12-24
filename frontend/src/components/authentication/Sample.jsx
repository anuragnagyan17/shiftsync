import { toneClasses } from "@/shared/utils/tone";
import { Badge } from "../../shared/ui/badge.jsx";
import React from "react";
import { CheckCircle2 } from "lucide-react";
import { Avatar } from "../../shared/ui/Identity.jsx";

const sample = [
  [0, 0, 3, 1, 1],
  [1, 1, 0, 3, 0],
  [2, 2, 2, 3, 2],
  [3, 0, 1, 2, 3],
];
export function Sample() {
  return (
    <div className="sample rounded-[19px] bg-card p-[23px] [transform:rotate(-4deg)] [box-shadow:0_20px_45px_#16084846] [&_p]:text-[11px]! [&_p]:mt-[14px] max-[780.01px]:p-[15px]">
      <div className="between flex items-center justify-between flex-wrap gap-[14px]">
        <h2 className="text-[17px] tracking-[-0.03em] font-[650]">
          Team schedule
        </h2>
        <Badge className="mint bg-success-soft text-success">
          <CheckCircle2 />
          Covered
        </Badge>
      </div>
      <div className="mini grid grid-cols-[auto_repeat(5,_1fr)] gap-[8px] text-center items-center text-[12px] mt-[20px] [&>i]:grid [&>i]:place-items-center [&>i]:not-italic [&>i]:text-[clamp(9px,_1vw,_12px)] [&>i]:font-[600] [&>i]:h-[30px] [&>i]:rounded-[6px] [&_.off]:bg-background max-[780.01px]:gap-[5px] max-[780.01px]:text-[10px] [&>i.purple]:bg-[#dcd6ff] [&>i.purple]:text-[#503eb7] [&>i.mint]:bg-[#b9f1db] [&>i.mint]:text-[#13583f] [&>i.blue]:bg-[#c3e2ff] [&>i.blue]:text-[#22558c] max-[480.01px]:[&_.person_.face]:hidden max-[480.01px]:gap-[3px]">
        <span />{" "}
        {["Mon", "Tue", "Wed", "Thu", "Fri"].map((x) => (
          <b key={x}>{x}</b>
        ))}
        {["Anita", "Rahul", "Sneha", "Vikram"].map((n, i) => (
          <React.Fragment key={n}>
            <div className="person flex items-center gap-[9px]">
              <Avatar name={n} />
              {n}
            </div>
            {[0, 1, 2, 3, 4].map((j) => (
              <i
                key={j}
                className={toneClasses(
                  ["purple", "mint", "blue", "off"][sample[i][j]],
                )}
              >
                {["07:00", "15:00", "23:00", "–"][sample[i][j]]}
              </i>
            ))}
          </React.Fragment>
        ))}
      </div>
      <p className="text-muted-foreground text-[13px]">Sample week</p>
    </div>
  );
}
