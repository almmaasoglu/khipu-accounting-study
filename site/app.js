/* ==========================================================================
   Minimalist Editorial SVG Figures & Lightweight Hover Tooltips
   Zero nested boxes; pure SQLite-backed data from data/figures_data.json
   ========================================================================== */

(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const COLORS = {
    ink: "#141413",
    secondary: "#30302e",
    muted: "#5e5d59",
    faint: "#87867f",
    grid: "#e6e4db",
    axis: "#c2c0b6",
    bg: "#faf9f5",
    clay: "#d97757",
    claySoft: "#f3dcd2",
    mineral: "#629987",
    olive: "#788c5d",
    ochre: "#cf8a24",
    sky: "#6a9bcc",
    plum: "#827dbd",
    barMuted: "#b0aea5",
    cordStroke: "#a9a496",
  };

  function el(tag, attrs = {}, text = null) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    }
    if (text !== null) node.textContent = String(text);
    return node;
  }

  function fmtNum(n) {
    if (n === null || n === undefined) return "—";
    return Number(n).toLocaleString("en-US");
  }

  /* ------------------------------------------------------------------------
     Floating Hover Tooltip (zero resting clutter inside chart cards)
     ------------------------------------------------------------------------ */
  const tooltipEl = document.getElementById("chartTooltip");
  function showTooltip(evt, title, body, meta = "") {
    if (!tooltipEl) return;
    tooltipEl.innerHTML =
      `<strong>${title}</strong>${body}` +
      (meta ? `<span class="chart-tooltip-meta">${meta}</span>` : "");
    tooltipEl.classList.add("is-visible");
    positionTooltip(evt);
  }

  function positionTooltip(evt) {
    if (!tooltipEl || !evt) return;
    const pad = 14;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const rect = tooltipEl.getBoundingClientRect();
    let x = evt.clientX + 14;
    let y = evt.clientY - rect.height - 12;
    if (x + rect.width > vw - pad) x = Math.max(pad, evt.clientX - rect.width - 14);
    if (y < pad) y = Math.min(vh - rect.height - pad, evt.clientY + 18);
    tooltipEl.style.left = `${x}px`;
    tooltipEl.style.top = `${y}px`;
  }

  function hideTooltip() {
    if (tooltipEl) tooltipEl.classList.remove("is-visible");
  }

  window.addEventListener("scroll", hideTooltip, { passive: true });
  document.addEventListener("click", (e) => {
    if (!e.target.closest?.(".interactive-node")) hideTooltip();
  });

  function bindTooltip(node, getContent) {
    node.addEventListener("mouseenter", (e) => {
      const { title, body, meta } = getContent();
      showTooltip(e, title, body, meta);
    });
    node.addEventListener("mousemove", positionTooltip);
    node.addEventListener("mouseleave", hideTooltip);
    node.addEventListener("click", (e) => {
      const { title, body, meta } = getContent();
      showTooltip(e, title, body, meta);
    });
  }

  /* ------------------------------------------------------------------------
     1. Navigation: Deterministic ScrollSpy, Compact Chapter Bar, Copy
     ------------------------------------------------------------------------ */
  function initNavigation() {
    const sections = Array.from(document.querySelectorAll("h2[id]")).filter(
      (h) => h.id !== "footnotes"
    );
    const desktopLinks = Array.from(document.querySelectorAll("#desktopToc a"));
    const mobileLinks = Array.from(document.querySelectorAll("#chapterMenu a"));
    const bar = document.getElementById("chapterBar");
    const toggle = document.getElementById("chapterToggle");
    const numEl = document.getElementById("chapterCurrentNum");
    const titleEl = document.getElementById("chapterCurrentTitle");

    if (toggle && bar) {
      toggle.addEventListener("click", () => {
        const open = bar.classList.toggle("is-open");
        toggle.setAttribute("aria-expanded", String(open));
      });
      mobileLinks.forEach((a) =>
        a.addEventListener("click", () => {
          bar.classList.remove("is-open");
          toggle.setAttribute("aria-expanded", "false");
        })
      );
      document.addEventListener("click", (e) => {
        if (!bar.contains(e.target)) {
          bar.classList.remove("is-open");
          toggle.setAttribute("aria-expanded", "false");
        }
      });
    }

    const titles = {};
    mobileLinks.forEach((a) => {
      const id = a.dataset.section;
      const num = a.querySelector(".toc-num")?.textContent || "";
      const txt = a.querySelector("span:last-child")?.textContent || "";
      titles[id] = { num, txt };
    });

    function setActive(id) {
      desktopLinks.forEach((a) => a.classList.toggle("is-active", a.dataset.section === id));
      mobileLinks.forEach((a) => a.classList.toggle("is-active", a.dataset.section === id));
      if (titles[id] && numEl && titleEl) {
        numEl.textContent = titles[id].num;
        titleEl.textContent = titles[id].txt;
      }
    }

    function updateActiveFromScroll() {
      const threshold = Math.max(180, Math.round(window.innerHeight * 0.38));
      let activeId = sections[0]?.id;
      for (const s of sections) {
        if (s.getBoundingClientRect().top <= threshold) {
          activeId = s.id;
        } else {
          break;
        }
      }
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 40) {
        activeId = sections[sections.length - 1]?.id || activeId;
      }
      if (activeId) setActive(activeId);
    }

    let rafPending = false;
    window.addEventListener(
      "scroll",
      () => {
        if (rafPending) return;
        rafPending = true;
        requestAnimationFrame(() => {
          updateActiveFromScroll();
          rafPending = false;
        });
      },
      { passive: true }
    );
    window.addEventListener("resize", updateActiveFromScroll, { passive: true });
    updateActiveFromScroll();

    document.querySelectorAll(".copy-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const target = document.getElementById(btn.dataset.copy);
        if (!target) return;
        try {
          await navigator.clipboard.writeText(target.textContent);
          const orig = btn.textContent;
          btn.textContent = "Copied";
          setTimeout(() => (btn.textContent = orig), 1600);
        } catch {
          btn.textContent = "Select text";
        }
      });
    });
  }

  /* ------------------------------------------------------------------------
     2. Figure 1: Minimalist Berlin KH0118 <-> KH0471 Alignment (Zero Boxes!)
     ------------------------------------------------------------------------ */
  function renderFig1(data) {
    const wrap = document.getElementById("fig1Container");
    if (!wrap) return;

    const rows = data.berlin_cl_1_10;
    const W = 860;
    const H = 268;
    const leftPad = 122;
    const rightPad = 20;
    const colW = (W - leftPad - rightPad) / 10;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Berlin KH0118 and KH0471 header alignment" });

    const yTopLine = 48;
    const yTopNum = 84;
    const yBotNum = 172;
    const yBotLine = 198;

    // Clean typographic row labels
    svg.appendChild(el("text", { x: 4, y: yTopLine + 4, fill: COLORS.ink, "font-size": 12.5, "font-weight": 600 }, "KH0118"));
    svg.appendChild(el("text", { x: 4, y: yTopLine + 19, fill: COLORS.muted, "font-size": 10.5 }, "Pachacamac · VA42527"));

    svg.appendChild(el("text", { x: 4, y: yBotLine + 6, fill: COLORS.ink, "font-size": 12.5, "font-weight": 600 }, "KH0471"));
    svg.appendChild(el("text", { x: 4, y: yBotLine + 21, fill: COLORS.clay, "font-size": 10.5 }, "Unknown · VA 66837"));

    // Primary cord hairlines
    svg.appendChild(el("line", { x1: leftPad - 10, y1: yTopLine, x2: W - rightPad + 6, y2: yTopLine, stroke: COLORS.axis, "stroke-width": 2 }));
    svg.appendChild(el("line", { x1: leftPad - 10, y1: yBotLine, x2: W - rightPad + 6, y2: yBotLine, stroke: COLORS.axis, "stroke-width": 2 }));

    // Subtle group labels
    [
      { x1: 0, x2: 3, label: "Group 2 (#8–#11)" },
      { x1: 4, x2: 8, label: "Group 3 (#12–#16)" },
      { x1: 9, x2: 9, label: "G4.1" },
    ].forEach((b) => {
      const bx1 = leftPad + b.x1 * colW + 8;
      const bx2 = leftPad + (b.x2 + 1) * colW - 8;
      svg.appendChild(el("line", { x1: bx1, y1: 24, x2: bx2, y2: 24, stroke: COLORS.grid, "stroke-width": 1 }));
      svg.appendChild(el("text", { x: (bx1 + bx2) / 2, y: 16, "text-anchor": "middle", fill: COLORS.faint, "font-size": 10 }, b.label));
    });

    rows.forEach((r, i) => {
      const cx = leftPad + i * colW + colW * 0.5;
      const g = el("g", { class: "interactive-node", tabindex: "0" });
      const color = r.status === "exact" ? COLORS.mineral : r.status === "swap" ? COLORS.ochre : COLORS.sky;
      const isBroken = r.status === "reconstructed";

      // Invisible generous hit area for hover
      g.appendChild(el("rect", { x: leftPad + i * colW + 2, y: 30, width: colW - 4, height: H - 34, fill: "transparent" }));

      // Top cord stem & ordinal
      g.appendChild(el("line", { x1: cx, y1: yTopLine, x2: cx, y2: yTopNum - 14, stroke: COLORS.cordStroke, "stroke-width": 1.6 }));
      g.appendChild(el("circle", { cx, cy: yTopLine, r: 2.3, fill: COLORS.ink }));
      g.appendChild(el("text", { x: cx + 6, y: yTopLine + 13, fill: COLORS.faint, "font-size": 9, "font-family": "JetBrains Mono, monospace" }, `#${r.kh0118.ordinal}`));

      // Clean unboxed top number
      g.appendChild(
        el("text", { x: cx, y: yTopNum, "text-anchor": "middle", fill: COLORS.ink, "font-size": 12.5, "font-weight": 600, "font-family": "JetBrains Mono, monospace" }, String(r.kh0118.value))
      );

      // Clean connecting hairline + small center dot
      g.appendChild(
        el("line", {
          x1: cx,
          y1: yTopNum + 10,
          x2: cx,
          y2: yBotNum - 18,
          stroke: color,
          "stroke-width": 1.7,
          "stroke-dasharray": isBroken ? "3 3" : null,
        })
      );
      const midY = (yTopNum + 10 + yBotNum - 18) / 2;
      if (r.status === "swap") {
        g.appendChild(el("text", { x: cx, y: midY + 3, "text-anchor": "middle", fill: COLORS.ochre, "font-size": 9.5, "font-weight": 600, style: "paint-order:stroke;stroke:#faf9f5;stroke-width:5px;" }, "100↔10"));
      } else if (isBroken) {
        g.appendChild(el("text", { x: cx, y: midY + 3, "text-anchor": "middle", fill: COLORS.sky, "font-size": 9, "font-weight": 500, style: "paint-order:stroke;stroke:#faf9f5;stroke-width:5px;" }, "reconst."));
      } else {
        g.appendChild(el("circle", { cx, cy: midY, r: 3, fill: color }));
      }

      // Clean unboxed bottom number
      g.appendChild(
        el(
          "text",
          {
            x: cx,
            y: yBotNum,
            "text-anchor": "middle",
            fill: isBroken ? COLORS.sky : r.status === "swap" ? COLORS.ochre : COLORS.ink,
            "font-size": isBroken ? 10.5 : 12.5,
            "font-weight": 600,
            "font-family": "JetBrains Mono, monospace",
          },
          isBroken ? `[${r.kh0118.value}]` : String(r.kh0471_head.value)
        )
      );

      // Minimalist 8-cord cluster below KH0471 primary line
      const headX = cx - 21;
      g.appendChild(el("line", { x1: cx, y1: yBotNum + 7, x2: cx, y2: yBotLine, stroke: color, "stroke-width": 1.4 }));
      g.appendChild(el("line", { x1: headX, y1: yBotLine, x2: headX, y2: isBroken ? yBotLine + 16 : yBotLine + 38, stroke: isBroken ? COLORS.sky : COLORS.ink, "stroke-width": 1.8, "stroke-dasharray": isBroken ? "2 2" : null }));
      r.kh0471_followers.forEach((f, fi) => {
        const fx = headX + 6.5 + fi * 6;
        const flen = f.termination === "B" ? 17 : 32;
        g.appendChild(el("line", { x1: fx, y1: yBotLine, x2: fx, y2: yBotLine + flen, stroke: f.color_hex || COLORS.barMuted, "stroke-width": 1.5, "stroke-opacity": 0.85 }));
      });

      g.appendChild(el("text", { x: cx, y: yBotLine + 52, "text-anchor": "middle", fill: COLORS.muted, "font-size": 9.5 }, `Cl ${r.cluster} (#${r.kh0471_head.ordinal})`));

      bindTooltip(g, () => {
        const k118 = r.kh0118;
        const k471 = r.kh0471_head;
        if (r.status === "exact") {
          return {
            title: `Cluster ${r.cluster} · Exact match (${fmtNum(k118.value)})`,
            body: `KH0118 #${k118.ordinal} matches KH0471 header #${k471.ordinal} to the single digit (both white, verso, S-ply). Seven dyed followers sum to ${fmtNum(r.follower_sum)} (${r.broken_followers} broken).`,
            meta: `CORD_ID ${k118.cord_id} ↔ ${k471.cord_id}`,
          };
        }
        if (r.status === "swap") {
          return {
            title: `Cluster ${r.cluster} · Single-tier swap (3,102 ↔ 3,012)`,
            body: `Identical thousands (3) and units (2), with a single knot shifted between the 100s tier on KH0118 #10 and the 10s tier on KH0471 #17.`,
            meta: `CORD_ID ${k118.cord_id} ↔ ${k471.cord_id}`,
          };
        }
        return {
          title: `Cluster ${r.cluster} · Reconstructed broken stub (${fmtNum(k118.value)})`,
          body: `KH0471 #${k471.ordinal} is broken at ${k471.length} cm with no surviving knots. Original value reconstructed from KH0118 #${k118.ordinal} as ${fmtNum(k118.value)}.`,
          meta: `CORD_ID ${k471.cord_id} · TERMINATION='B'`,
        };
      });

      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     3. Figure 2: Clean Quantitative Knot Height Plot (KH0471 Cl 11-12)
     ------------------------------------------------------------------------ */
  function renderFig2(data) {
    const wrap = document.getElementById("fig2Container");
    if (!wrap) return;

    const rows = data.berlin_cl_11_12;
    const W = 860;
    const H = 356;
    const leftPad = 86;
    const rightPad = 24;
    const topPad = 46;
    const botPad = 62;
    const plotH = H - topPad - botPad;
    const colW = (W - leftPad - rightPad) / 10;
    const maxCm = 30;
    const yScale = (cm) => topPad + (Math.min(cm, maxCm) / maxCm) * plotH;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Physical knot heights on KH0471 Clusters 11 and 12" });

    // Subtle decimal-tier bands
    [
      { lo: 5.5, hi: 6.5, label: "1000s", sub: "5.5–6.5 cm", fill: "#f0eee6" },
      { lo: 11.0, hi: 12.5, label: "100s", sub: "11–12.5 cm", fill: "#f0eee6" },
      { lo: 18.0, hi: 19.0, label: "10s", sub: "18–19 cm", fill: "#f6e5dc" },
      { lo: 24.0, hi: 25.0, label: "1s", sub: "24–25 cm", fill: "#f0eee6" },
    ].forEach((b) => {
      const y1 = yScale(b.lo);
      const y2 = yScale(b.hi);
      svg.appendChild(el("rect", { x: leftPad, y: y1, width: W - leftPad - rightPad, height: Math.max(12, y2 - y1), fill: b.fill }));
      svg.appendChild(el("text", { x: leftPad - 10, y: (y1 + y2) / 2 + 1, "text-anchor": "end", fill: b.label === "10s" ? COLORS.clay : COLORS.secondary, "font-size": 10.5, "font-weight": 600 }, b.label));
      svg.appendChild(el("text", { x: leftPad - 10, y: (y1 + y2) / 2 + 12, "text-anchor": "end", fill: COLORS.faint, "font-size": 9 }, b.sub));
    });

    [0, 15, 30].forEach((cm) => {
      const y = yScale(cm);
      svg.appendChild(el("line", { x1: leftPad, y1: y, x2: W - rightPad, y2: y, stroke: cm === 0 ? COLORS.axis : COLORS.grid, "stroke-width": cm === 0 ? 1.6 : 0.8 }));
      svg.appendChild(el("text", { x: leftPad - 10, y: y + 3.5, "text-anchor": "end", fill: COLORS.faint, "font-size": 9.5 }, `${cm} cm`));
    });

    const divX = leftPad + 5 * colW;
    svg.appendChild(el("line", { x1: divX, y1: 18, x2: divX, y2: H - botPad + 6, stroke: COLORS.axis, "stroke-width": 1, "stroke-dasharray": "3 3" }));
    svg.appendChild(el("text", { x: leftPad + 2.5 * colW, y: 16, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Cluster 11 (#81–#85) ↔ KH0118 Group 3"));
    svg.appendChild(el("text", { x: leftPad + 7.5 * colW, y: 16, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Cluster 12 (#86–#90) ↔ KH0118 Group 4"));

    rows.forEach((r, i) => {
      const cx = leftPad + i * colW + colW * 0.5;
      const g = el("g", { class: "interactive-node", tabindex: "0" });
      const k471 = r.kh0471;
      const k118 = r.kh0118;
      const accent = r.status === "okr_error" ? COLORS.clay : r.status === "exact" ? COLORS.mineral : COLORS.muted;

      g.appendChild(el("rect", { x: leftPad + i * colW + 2, y: topPad - 20, width: colW - 4, height: plotH + 74, fill: "transparent" }));
      g.appendChild(el("text", { x: cx, y: topPad - 20, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9 }, `118:${k118.value}`));
      g.appendChild(el("text", { x: cx, y: topPad - 7, "text-anchor": "middle", fill: accent, "font-size": 10.5, "font-weight": 600, "font-family": "JetBrains Mono, monospace" }, `#${k471.ordinal}`));

      const isBrk = k471.termination === "B";
      const stemEndCm = k471.length ? Math.min(k471.length, maxCm) : maxCm;
      g.appendChild(
        el("line", {
          x1: cx,
          y1: yScale(0),
          x2: cx,
          y2: yScale(stemEndCm),
          stroke: r.status === "okr_error" ? COLORS.clay : COLORS.cordStroke,
          "stroke-width": r.status === "okr_error" ? 2 : 1.5,
          "stroke-dasharray": isBrk ? "3 2" : null,
        })
      );

      if (isBrk && k471.length <= maxCm) {
        const by = yScale(k471.length);
        g.appendChild(el("line", { x1: cx - 5, y1: by, x2: cx + 5, y2: by, stroke: COLORS.clay, "stroke-width": 1.4 }));
        g.appendChild(el("text", { x: cx, y: by + 11, "text-anchor": "middle", fill: COLORS.faint, "font-size": 8.5 }, `brk ${k471.length}cm`));
      }

      k471.knot_clusters.forEach((kc) => {
        if (kc.start_pos === null) return;
        const ky = yScale(kc.start_pos);
        const isErrKnot =
          (k471.ordinal === 82 && Math.abs(kc.start_pos - 18.5) < 0.5) ||
          (k471.ordinal === 87 && Math.abs(kc.start_pos - 19.0) < 0.5);

        if (isErrKnot) {
          g.appendChild(el("circle", { cx, cy: ky, r: 8.5, fill: COLORS.claySoft, stroke: COLORS.clay, "stroke-width": 1.4 }));
        }
        g.appendChild(
          el("circle", {
            cx,
            cy: ky,
            r: isErrKnot ? 4.4 : 3.5,
            fill: isErrKnot ? COLORS.clay : r.status === "exact" ? COLORS.mineral : COLORS.secondary,
            stroke: COLORS.bg,
            "stroke-width": 1,
          })
        );
        const label = kc.type_code === "L" ? `L(${kc.value})` : `${kc.type_code}×${kc.count}`;
        g.appendChild(
          el("text", {
            x: cx + (isErrKnot ? 12 : 7),
            y: ky + 3,
            fill: isErrKnot ? COLORS.clay : COLORS.muted,
            "font-size": 8.8,
            "font-weight": isErrKnot ? 600 : 400,
            "font-family": "JetBrains Mono, monospace",
          }, label)
        );
      });

      const footY = H - botPad + 20;
      g.appendChild(el("text", { x: cx, y: footY, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9, "font-family": "JetBrains Mono, monospace" }, `OKR ${k471.value ?? "—"}`));
      const verdictTxt =
        r.status === "okr_error" ? `→ ${r.cm_implied}` : r.status === "exact" ? "exact" : k471.value ? "prefix ok" : "3cm stub";
      g.appendChild(el("text", { x: cx, y: footY + 14, "text-anchor": "middle", fill: accent, "font-size": 9.5, "font-weight": 600 }, verdictTxt));

      bindTooltip(g, () => {
        const kcs = k471.knot_clusters.length
          ? k471.knot_clusters.map((k) => `${k.type_code}×${k.count} @ ${k.start_pos} cm`).join(", ")
          : "no surviving knots";
        if (r.status === "okr_error") {
          return {
            title: `OKR Tier Error · Cord #${k471.ordinal}`,
            body: r.error_note,
            meta: `CORD_ID ${k471.cord_id} · ${kcs}`,
          };
        }
        return {
          title: `Cord #${k471.ordinal} ↔ KH0118 #${k118.ordinal} (${fmtNum(k118.value)})`,
          body: r.status === "exact"
            ? `Exact four-digit match at ${fmtNum(k118.value)}.`
            : `Broken at ${k471.length} cm; surviving upper knots match the prefix of ${fmtNum(k118.value)}.`,
          meta: `CORD_ID ${k471.cord_id} · ${kcs}`,
        };
      });

      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     4. Figure 3: Inkawasi 21-Group Reconciliation (Clean Flat Legend Filter)
     ------------------------------------------------------------------------ */
  function renderFig3(data) {
    const wrap = document.getElementById("fig3Container");
    const legend = document.getElementById("fig3Legend");
    if (!wrap) return;

    const groups = data.inkawasi_groups;
    const W = 860;
    const H = 344;
    const leftPad = 54;
    const rightPad = 18;
    const topPad = 24;
    const botPad = 82;
    const plotW = W - leftPad - rightPad;
    const plotH = H - topPad - botPad;
    const maxVal = 4600;
    const yScale = (v) => topPad + plotH - (v / maxVal) * plotH;
    const step = plotW / groups.length;
    const barW = Math.min(24, step * 0.62);

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Inkawasi 21-group sum reconciliation" });

    const defs = el("defs");
    const pat = el("pattern", { id: "shortfallHatch", width: 5, height: 5, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
    pat.appendChild(el("line", { x1: 0, y1: 0, x2: 0, y2: 5, stroke: COLORS.clay, "stroke-width": 1.3, "stroke-opacity": 0.55 }));
    defs.appendChild(pat);
    svg.appendChild(defs);

    [0, 1000, 2000, 3000, 4000].forEach((v) => {
      const y = yScale(v);
      svg.appendChild(el("line", { x1: leftPad, y1: y, x2: W - rightPad, y2: y, stroke: v === 0 ? COLORS.axis : COLORS.grid, "stroke-width": v === 0 ? 1.2 : 0.8 }));
      svg.appendChild(el("text", { x: leftPad - 8, y: y + 3.5, "text-anchor": "end", fill: COLORS.faint, "font-size": 10 }, fmtNum(v)));
    });

    const colorByStatus = {
      exact: COLORS.mineral,
      compound_le: COLORS.ochre,
      broken_untied: COLORS.clay,
      hundreds_shift: COLORS.plum,
    };

    const barNodes = [];
    groups.forEach((g, i) => {
      const cx = leftPad + i * step + step * 0.5;
      const bx = cx - barW / 2;
      const fill = colorByStatus[g.status] || COLORS.barMuted;
      const node = el("g", { class: "interactive-node", "data-status": g.status, tabindex: "0" });

      if (g.group === 22) {
        const dx = leftPad + i * step;
        svg.appendChild(el("line", { x1: dx, y1: topPad, x2: dx, y2: topPad + plotH, stroke: COLORS.axis, "stroke-width": 1, "stroke-dasharray": "3 3" }));
        svg.appendChild(el("text", { x: dx - 4, y: topPad + 12, "text-anchor": "end", fill: COLORS.faint, "font-size": 9 }, "G21 divider"));
      }

      if (g.target_val && g.target_val > g.kh0517_sum && g.status === "broken_untied") {
        const yTop = yScale(g.target_val);
        const ySum = yScale(g.kh0517_sum);
        node.appendChild(el("rect", { x: bx, y: yTop, width: barW, height: ySum - yTop, fill: "url(#shortfallHatch)", stroke: COLORS.clay, "stroke-width": 0.8, "stroke-dasharray": "2 2" }));
      }

      const yBar = yScale(g.kh0517_sum);
      node.appendChild(el("rect", { x: bx, y: yBar, width: barW, height: yScale(0) - yBar, rx: 1.5, fill, "fill-opacity": 0.88 }));

      if (g.target_val) {
        const yt = yScale(g.target_val);
        node.appendChild(el("line", { x1: bx - 2.5, y1: yt, x2: bx + barW + 2.5, y2: yt, stroke: COLORS.ink, "stroke-width": 1.6 }));
      }

      const topVal = Math.max(g.kh0517_sum, g.target_val || 0);
      node.appendChild(
        el("text", {
          x: cx,
          y: yScale(topVal) - 8,
          "text-anchor": "middle",
          fill: g.status === "exact" ? COLORS.secondary : fill,
          "font-size": 8.5,
          "font-weight": g.status === "exact" ? 500 : 600,
          "font-family": "JetBrains Mono, monospace",
          style: "paint-order:stroke;stroke:#faf9f5;stroke-width:3px;stroke-linejoin:round;",
        }, g.status === "exact" ? String(g.kh0517_sum) : g.diff > 0 ? `+${g.diff}` : String(g.diff))
      );

      node.appendChild(el("text", { x: cx, y: topPad + plotH + 16, "text-anchor": "middle", fill: COLORS.muted, "font-size": 9.5 }, `G${g.group}`));

      bindTooltip(node, () => {
        const cords = g.kh0517_cords.map((c) => (c.value !== null ? c.value : "brk")).join(" + ");
        const kh514Str = g.kh0514_val !== null ? ` · KH0514 #${g.kh0514_ord} = ${fmtNum(g.kh0514_val)}` : "";
        return {
          title: `Group ${g.group} · KH0517 sum ${fmtNum(g.kh0517_sum)} vs. ${fmtNum(g.kh0502_val)}`,
          body: `${g.note}${kh514Str}`,
          meta: `9 cords: ${cords}`,
        };
      });

      barNodes.push(node);
      svg.appendChild(node);
    });

    const ySpan = topPad + plotH + 34;
    svg.appendChild(el("line", { x1: leftPad + 4, y1: ySpan, x2: W - rightPad - 4, y2: ySpan, stroke: COLORS.mineral, "stroke-width": 1.8 }));
    svg.appendChild(el("text", { x: leftPad + 4, y: ySpan + 14, fill: COLORS.muted, "font-size": 9.5 }, "KH0502 (UR266) spans all 21 groups (G1–G22)"));

    const g5X = leftPad + 4 * step + 4;
    svg.appendChild(el("line", { x1: g5X, y1: ySpan + 24, x2: W - rightPad - 4, y2: ySpan + 24, stroke: COLORS.ink, "stroke-width": 1.4 }));
    svg.appendChild(el("text", { x: g5X, y: ySpan + 38, fill: COLORS.muted, "font-size": 9.5 }, "KH0514 (UR275) parallel overlap begins at G5 (Cl 1–17)"));

    if (legend) {
      const buttons = Array.from(legend.querySelectorAll("button[data-filter]"));
      buttons.forEach((btn) => {
        btn.addEventListener("click", () => {
          const filter = btn.dataset.filter;
          buttons.forEach((b) => {
            b.classList.toggle("is-selected", b === btn);
            b.classList.toggle("is-dimmed", filter !== "all" && b !== btn);
          });
          barNodes.forEach((n) => {
            n.style.opacity = filter === "all" || n.dataset.status === filter ? "1" : "0.14";
          });
        });
      });
    }

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     5. Figure 4: Clean KH0514 Subsidiary Closure Plot (Zero Zebra Clutter)
     ------------------------------------------------------------------------ */
  function renderFig4(data) {
    const wrap = document.getElementById("fig4Container");
    if (!wrap) return;

    const rows = data.inkawasi_closure;
    const W = 860;
    const rowH = 23;
    const topPad = 18;
    const botPad = 48;
    const H = topPad + rows.length * rowH + botPad;
    const leftPad = 122;
    const rightPad = 200;
    const plotW = W - leftPad - rightPad;

    const minX = -48;
    const maxX = 6;
    const xScale = (v) => leftPad + ((v - minX) / (maxX - minX)) * plotW;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "KH0514 accounting closure residuals before and after Level-2 subsidiaries" });

    [-40, -30, -20, -10, 0].forEach((v) => {
      const x = xScale(v);
      svg.appendChild(
        el("line", {
          x1: x,
          y1: topPad - 4,
          x2: x,
          y2: H - botPad,
          stroke: v === 0 ? COLORS.mineral : COLORS.grid,
          "stroke-width": v === 0 ? 1.6 : 0.8,
          "stroke-dasharray": v === 0 ? null : "3 3",
        })
      );
      svg.appendChild(
        el("text", { x, y: H - botPad + 16, "text-anchor": "middle", fill: v === 0 ? COLORS.mineral : COLORS.faint, "font-size": 10, "font-weight": v === 0 ? 600 : 400 }, v === 0 ? "0 (exact)" : String(v))
      );
    });
    svg.appendChild(el("text", { x: leftPad + plotW / 2, y: H - 8, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Accounting residual: (followers + subsidiaries) − cluster leader"));

    rows.forEach((r, i) => {
      const cy = topPad + i * rowH + rowH * 0.5;
      const g = el("g", { class: "interactive-node", tabindex: "0" });

      g.appendChild(el("rect", { x: 0, y: cy - rowH / 2, width: W, height: rowH, fill: "transparent" }));
      g.appendChild(el("line", { x1: leftPad, y1: cy, x2: W - rightPad, y2: cy, stroke: COLORS.grid, "stroke-width": 0.5 }));
      g.appendChild(el("text", { x: 4, y: cy + 3.5, fill: COLORS.ink, "font-size": 11, "font-weight": 500 }, `Cl ${r.cluster} (${fmtNum(r.leader_val)})`));

      const xBefore = xScale(r.res_before);
      const xAfter = xScale(r.res_after);
      const moved = r.res_before !== r.res_after;

      if (moved) {
        g.appendChild(el("line", { x1: xBefore, y1: cy, x2: xAfter, y2: cy, stroke: COLORS.mineral, "stroke-width": 1.6 }));
        g.appendChild(el("circle", { cx: xBefore, cy, r: 3.4, fill: COLORS.barMuted }));
      }

      const finalColor = r.res_after === 0 ? COLORS.mineral : r.has_broken_l2 ? COLORS.clay : COLORS.ochre;
      g.appendChild(el("circle", { cx: xAfter, cy, r: 4.3, fill: finalColor, stroke: COLORS.bg, "stroke-width": 1 }));

      let noteTxt = "0 (exact)";
      if (moved && r.res_after === 0) {
        noteTxt = `${r.res_before} → 0 (+${r.l2_subs_sum} sub)`;
      } else if (r.res_after !== 0 && r.has_broken_l2) {
        noteTxt = moved ? `${r.res_before} → ${r.res_after > 0 ? "+" : ""}${r.res_after} (brk L2)` : `${r.res_after} (brk KB/MB stub)`;
      } else if (r.res_after !== 0) {
        noteTxt = `${r.res_after}`;
      }

      g.appendChild(el("text", { x: W - rightPad + 14, y: cy + 3.5, fill: finalColor === COLORS.mineral ? COLORS.secondary : finalColor, "font-size": 10, "font-family": "JetBrains Mono, monospace" }, noteTxt));

      bindTooltip(g, () => {
        const subs = r.l2_subs.length
          ? r.l2_subs.map((s) => `${s.full_color || "?"}=${s.value ?? "brk"}${s.termination === "B" ? "[brk]" : ""}`).join(", ")
          : "none";
        return {
          title: `KH0514 Cluster ${r.cluster} (leader #${r.leader_ord} = ${fmtNum(r.leader_val)})`,
          body: `L1 followers sum to ${fmtNum(r.l1_followers_sum)} (residual ${r.res_before}); adding L2 subsidiaries (+${fmtNum(r.l2_subs_sum)}) gives residual ${r.res_after}.`,
          meta: `L2 subsidiaries: ${subs}`,
        };
      });

      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     6. Figure 5A & 5B: Significance Ladder & 200,000-Shuffle Histogram
     ------------------------------------------------------------------------ */
  function renderFig5(data) {
    const wrapA = document.getElementById("fig5aContainer");
    if (wrapA) {
      const items = data.significance_ladder;
      const shortSubs = {
        decoys: "4.77M cells · 0 false positives",
        colonial: "286.9M tests · 0 promoted",
        berlin: "Cl 1–10 · k = 7 exact 4-digit",
        inkawasi: "9-cord sums · k = 11 exact",
      };
      const W = 540;
      const H = 286;
      const leftPad = 186;
      const rightPad = 24;
      const topPad = 32;
      const botPad = 42;
      const plotW = W - leftPad - rightPad;
      const plotH = H - topPad - botPad;
      const maxX = 25;
      const xScale = (v) => leftPad + (v / maxX) * plotW;

      const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Significance ladder across sweeps" });

      [0, 5, 10, 15, 20, 25].forEach((v) => {
        const x = xScale(v);
        svg.appendChild(el("line", { x1: x, y1: topPad, x2: x, y2: H - botPad, stroke: COLORS.grid, "stroke-width": 0.8 }));
        svg.appendChild(el("text", { x, y: H - botPad + 16, "text-anchor": "middle", fill: COLORS.faint, "font-size": 10 }, String(v)));
      });
      svg.appendChild(el("text", { x: leftPad + plotW / 2, y: H - 6, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Statistical surprise: −log₁₀(p)"));

      // Draw Bonferroni gate line FIRST so solid discovery bars sit cleanly on top of it
      const gateX = xScale(9.73);
      svg.appendChild(el("line", { x1: gateX, y1: topPad - 6, x2: gateX, y2: H - botPad, stroke: COLORS.clay, "stroke-width": 1.2, "stroke-dasharray": "3 3" }));
      svg.appendChild(el("text", { x: gateX, y: topPad - 12, "text-anchor": "middle", fill: COLORS.clay, "font-size": 9.5, "font-weight": 600 }, "53.17M Bonf. gate (9.73)"));

      const haloStyle = "paint-order:stroke;stroke:#faf9f5;stroke-width:4.5px;stroke-linejoin:round;";
      const rowStep = plotH / items.length;
      items.forEach((it, i) => {
        const cy = topPad + i * rowStep + rowStep * 0.5;
        svg.appendChild(el("text", { x: leftPad - 12, y: cy - 2, "text-anchor": "end", fill: COLORS.ink, "font-size": 11, "font-weight": it.kind === "discovery" ? 600 : 500 }, it.label));
        svg.appendChild(el("text", { x: leftPad - 12, y: cy + 12, "text-anchor": "end", fill: COLORS.faint, "font-size": 9.2 }, shortSubs[it.id] || it.sublabel));

        const xRaw = xScale(it.raw_neglog10);
        if (it.kind === "null") {
          svg.appendChild(el("rect", { x: leftPad, y: cy - 7, width: xRaw - leftPad, height: 14, rx: 2, fill: COLORS.barMuted, "fill-opacity": 0.5 }));
          svg.appendChild(el("text", { x: xRaw + 6, y: cy + 3.5, fill: COLORS.muted, "font-size": 9.5, "font-family": "JetBrains Mono, monospace", style: haloStyle }, `raw ${it.raw_str} (Bonf 1)`));
        } else {
          const xBonf = xScale(it.bonf_neglog10);
          svg.appendChild(el("line", { x1: xBonf, y1: cy, x2: xRaw, y2: cy, stroke: COLORS.clay, "stroke-width": 1.6, "stroke-dasharray": "3 2" }));
          svg.appendChild(el("circle", { cx: xRaw, cy, r: 3.8, fill: COLORS.clay }));
          svg.appendChild(el("rect", { x: leftPad, y: cy - 8, width: xBonf - leftPad, height: 16, rx: 2, fill: COLORS.mineral }));
          svg.appendChild(el("text", { x: leftPad + 7, y: cy + 3.5, fill: "#fff", "font-size": 9.5, "font-weight": 600, "font-family": "JetBrains Mono, monospace" }, `Bonf ${it.bonf_str}`));
          svg.appendChild(el("text", { x: xRaw - 4, y: cy - 11, "text-anchor": "end", fill: COLORS.clay, "font-size": 9.2, "font-family": "JetBrains Mono, monospace", style: haloStyle }, `raw ${it.raw_str}`));
        }
      });

      wrapA.innerHTML = "";
      wrapA.appendChild(svg);
    }

    const wrapB = document.getElementById("fig5bContainer");
    if (wrapB) {
      const sh = data.boundary_shuffles;
      const W = 400;
      const H = 286;
      const leftPad = 50;
      const rightPad = 16;
      const topPad = 32;
      const botPad = 42;
      const plotW = W - leftPad - rightPad;
      const plotH = H - topPad - botPad;

      const bins = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
      const maxLog = 5.6;
      const yLog = (count) => (!count ? topPad + plotH : topPad + plotH - (Math.log10(count + 0.5) / maxLog) * plotH);
      const step = plotW / bins.length;
      const barW = step * 0.6;

      const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "200,000-shuffle boundary randomization histogram" });

      [1, 10, 100, 1000, 10000, 100000].forEach((v) => {
        const y = yLog(v);
        svg.appendChild(el("line", { x1: leftPad, y1: y, x2: W - rightPad, y2: y, stroke: COLORS.grid, "stroke-width": 0.8 }));
        svg.appendChild(el("text", { x: leftPad - 7, y: y + 3.5, "text-anchor": "end", fill: COLORS.faint, "font-size": 9.5 }, v >= 1000 ? `${v / 1000}k` : String(v)));
      });
      svg.appendChild(el("line", { x1: leftPad, y1: topPad + plotH, x2: W - rightPad, y2: topPad + plotH, stroke: COLORS.axis, "stroke-width": 1.2 }));

      // Clean open annotation in empty space (no inner dashed box!)
      const midEmptyX = leftPad + 7.2 * step;
      svg.appendChild(el("text", { x: midEmptyX, y: topPad + plotH * 0.55, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10 }, "0 / 200,000 trials"));
      svg.appendChild(el("text", { x: midEmptyX, y: topPad + plotH * 0.55 + 13, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9.5 }, "reached ≥ 4 hits"));

      bins.forEach((b, i) => {
        const cx = leftPad + i * step + step * 0.5;
        const cnt = sh.histogram[String(b)] || sh.histogram[b] || 0;
        if (cnt > 0) {
          const y = yLog(cnt);
          svg.appendChild(el("rect", { x: cx - barW / 2, y, width: barW, height: topPad + plotH - y, rx: 1.5, fill: COLORS.barMuted, "fill-opacity": 0.78 }));
          svg.appendChild(el("text", { x: cx, y: y - 5, "text-anchor": "middle", fill: COLORS.secondary, "font-size": 8.5, "font-family": "JetBrains Mono, monospace" }, cnt >= 1000 ? `${Math.round(cnt / 1000)}k` : String(cnt)));
        }
        svg.appendChild(el("text", { x: cx, y: topPad + plotH + 15, "text-anchor": "middle", fill: b === 11 ? COLORS.clay : COLORS.faint, "font-size": 9.5, "font-weight": b === 11 ? 700 : 400 }, String(b)));
      });

      const obsX = leftPad + 11 * step + step * 0.5;
      svg.appendChild(el("line", { x1: obsX, y1: topPad + 8, x2: obsX, y2: topPad + plotH, stroke: COLORS.clay, "stroke-width": 1.8 }));
      svg.appendChild(el("circle", { cx: obsX, cy: topPad + 10, r: 4.5, fill: COLORS.clay }));
      svg.appendChild(el("text", { x: obsX - 8, y: topPad + 13, "text-anchor": "end", fill: COLORS.clay, "font-size": 10.5, "font-weight": 600 }, "Observed: 11 / 17"));

      svg.appendChild(el("text", { x: leftPad + plotW / 2, y: H - 6, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Exact 4-digit matches to KH0502"));

      wrapB.innerHTML = "";
      wrapB.appendChild(svg);
    }
  }

  /* ------------------------------------------------------------------------
     7. Figure 6: Clean Minimalist 99-Minute Multi-Agent Swimlane
     ------------------------------------------------------------------------ */
  function renderFig6() {
    const wrap = document.getElementById("fig6Container");
    if (!wrap) return;

    const W = 860;
    const H = 258;
    const leftPad = 148;
    const rightPad = 24;
    const topPad = 40;
    const botPad = 34;
    const plotW = W - leftPad - rightPad;
    const xMin = (m) => leftPad + (m / 100) * plotW;

    const lanes = [
      { name: "Gemini 4 Neon", sub: "Steerer & board", y: topPad + 24 },
      { name: "Neon Subagents", sub: "Archival & red-team", y: topPad + 84 },
      { name: "GPT-6.3-Astra", sub: "Headless codex @ max", y: topPad + 150 },
    ];

    const bars = [
      { lane: 0, m1: 0, m2: 99, label: "Coordination, SQLite audits & Steerer overrides", color: "#dcd9ce" },
      { lane: 1, m1: 6, m2: 24, label: "KHP-02 Bench", color: COLORS.sky },
      { lane: 1, m1: 6, m2: 33, label: "KHP-03 80 JSONs", color: COLORS.sky, dy: 14 },
      { lane: 1, m1: 25, m2: 52, label: "KHP-04/B + 03B", color: COLORS.sky },
      { lane: 1, m1: 83, m2: 99, label: "KHP-07B Audit", color: COLORS.clay },
      { lane: 2, m1: 6, m2: 27, label: "KHP-01 OKR", color: COLORS.mineral },
      { lane: 2, m1: 28, m2: 54, label: "KHP-05 5-Mode", color: COLORS.mineral },
      { lane: 2, m1: 55, m2: 97, label: "KHP-06A (287M)", color: COLORS.mineral },
      { lane: 2, m1: 55, m2: 82, label: "KHP-06B (604×604)", color: COLORS.olive, dy: 15 },
    ];

    const milestones = [
      { m: 24, lane: 2, title: "23:02 UTC · Live Mid-Run Board Sync", body: "astra-okr polled board.py mid-run and absorbed KHP-02's KH0242 exclusion into a revised Top 15 valley priority handoff." },
      { m: 33, lane: 2, title: "23:11 UTC · Cross-Model Peer-Review Catch", body: "astra-matcher caught KH0326 cord 3021791 (NUM_TURNS=0 vs knot_value_type=6). Neon verified in SQLite and neon-bench reconciled it in 3m 55s." },
      { m: 55, lane: 0, title: "23:33 UTC · Steerer Override of Calibration HOLD", body: "Astra placed KHP-06 on hold over Santa's 3-feature floor (p=0.001775) despite 49/49 passing tests. Neon overrode the hold, resumed Astra on KHP-06A, and launched astra-k2k on KHP-06B." },
      { m: 60, lane: 2, title: "23:38 UTC · Astra vs. Astra Coverage Catch", body: "astra-k2k caught an empty-classification filter that had dropped 108 pendants of KH0049 and flagged Contreras's Dec 2026 arXiv:2612.08613 preprint." },
      { m: 98, lane: 1, title: "00:16 UTC · Red-Team Confirmation & Errata", body: "neon-redteam-k2k exposed the degenerate 10! head-only floor, confirmed Berlin & Inkawasi at Bonf ≤ 10⁻¹⁵, exposed 2 OKR cm-height coding errors, and closed KH0514 via L2 subsidiaries." },
    ];

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "99-minute multi-agent execution timeline" });

    [
      [0, "22:38"],
      [22, "23:00"],
      [42, "23:20"],
      [62, "23:40"],
      [82, "00:00"],
      [100, "00:18 UTC"],
    ].forEach(([m, lbl]) => {
      const x = xMin(m);
      svg.appendChild(el("line", { x1: x, y1: topPad - 6, x2: x, y2: H - botPad, stroke: COLORS.grid, "stroke-width": 0.8 }));
      svg.appendChild(el("text", { x, y: H - botPad + 16, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9.5 }, lbl));
    });

    lanes.forEach((l) => {
      svg.appendChild(el("text", { x: 4, y: l.y + 2, fill: COLORS.ink, "font-size": 11.5, "font-weight": 600 }, l.name));
      svg.appendChild(el("text", { x: 4, y: l.y + 15, fill: COLORS.faint, "font-size": 9.5 }, l.sub));
    });

    bars.forEach((b) => {
      const y = lanes[b.lane].y - 8 + (b.dy || 0);
      const x1 = xMin(b.m1);
      const w = Math.max(14, xMin(b.m2) - x1);
      svg.appendChild(el("rect", { x: x1, y, width: w, height: 12, rx: 2.5, fill: b.color, "fill-opacity": 0.86 }));
      if (w > 66) {
        svg.appendChild(el("text", { x: x1 + 6, y: y + 9, fill: b.lane === 0 ? COLORS.secondary : "#fff", "font-size": 8.5, "font-weight": 500 }, b.label));
      }
    });

    milestones.forEach((ms, idx) => {
      const cx = xMin(ms.m);
      const barTopY = lanes[ms.lane].y - 8;
      const pinY = barTopY - 16;
      const g = el("g", { class: "interactive-node", tabindex: "0" });
      g.appendChild(el("line", { x1: cx, y1: pinY + 7, x2: cx, y2: barTopY, stroke: COLORS.clay, "stroke-width": 1.2 }));
      g.appendChild(el("circle", { cx, cy: pinY, r: 7.2, fill: COLORS.clay, stroke: COLORS.bg, "stroke-width": 1.2 }));
      g.appendChild(el("text", { x: cx, y: pinY + 3, "text-anchor": "middle", fill: "#fff", "font-size": 8.5, "font-weight": 700 }, String(idx + 1)));

      bindTooltip(g, () => ({ title: ms.title, body: ms.body, meta: `Checkpoint ${idx + 1} of 5` }));
      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  async function boot() {
    initNavigation();
    renderFig6();
    try {
      const res = await fetch("data/figures_data.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      renderFig1(data);
      renderFig2(data);
      renderFig3(data);
      renderFig4(data);
      renderFig5(data);
    } catch (err) {
      console.error("Failed to load figures_data.json:", err);
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
