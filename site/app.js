/* ==========================================================================
   Interactive Editorial SVG Figures & Reading Navigation
   All numbers loaded directly from SQLite-exported data/figures_data.json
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
    panelBg: "#faf9f5",
    clay: "#d97757",
    claySoft: "#f3dcd2",
    mineral: "#629987",
    mineralSoft: "#dceae4",
    olive: "#788c5d",
    ochre: "#d4902a",
    ochreSoft: "#f6e7c8",
    sky: "#6a9bcc",
    skySoft: "#dfe9f4",
    plum: "#827dbd",
    plumSoft: "#e5e3f2",
    barMuted: "#b0aea5",
    whiteCord: "#f5f3eb",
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
     1. Navigation: Desktop ScrollSpy TOC, Mobile Chapter Bar, Copy Buttons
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
      const threshold = 165;
      let activeId = sections[0]?.id;
      for (const s of sections) {
        if (s.getBoundingClientRect().top <= threshold) {
          activeId = s.id;
        } else {
          break;
        }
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

    // Copy buttons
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
     2. Figure 1: Berlin KH0118 <-> KH0471 Cl 1-10 Alignment
     ------------------------------------------------------------------------ */
  function renderFig1(data) {
    const wrap = document.getElementById("fig1Container");
    const inspector = document.getElementById("fig1Inspector");
    if (!wrap) return;

    const rows = data.berlin_cl_1_10;
    const W = 860;
    const H = 310;
    const leftPad = 112;
    const rightPad = 24;
    const colW = (W - leftPad - rightPad) / 10;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Berlin KH0118 and KH0471 header alignment" });

    // Primary cord lines
    const yTopCord = 46;
    const yTopVal = 96;
    const yBotVal = 204;
    const yBotCord = 236;

    // Labels on left
    svg.appendChild(el("text", { x: 8, y: yTopCord + 4, fill: COLORS.ink, "font-size": 12.5, "font-weight": 600 }, "KH0118"));
    svg.appendChild(el("text", { x: 8, y: yTopCord + 20, fill: COLORS.muted, "font-size": 10.5 }, "VA42527 · Pachacamac"));
    svg.appendChild(el("text", { x: 8, y: yTopCord + 34, fill: COLORS.faint, "font-size": 10 }, "21 cords · W · V · S"));

    svg.appendChild(el("text", { x: 8, y: yBotCord + 6, fill: COLORS.ink, "font-size": 12.5, "font-weight": 600 }, "KH0471"));
    svg.appendChild(el("text", { x: 8, y: yBotCord + 22, fill: COLORS.clay, "font-size": 10.5, "font-weight": 500 }, "VA 66837 · Unknown"));
    svg.appendChild(el("text", { x: 8, y: yBotCord + 36, fill: COLORS.faint, "font-size": 10 }, "10×8 clusters · W heads"));

    // Top & bottom primary cord horizontal bars
    svg.appendChild(el("line", { x1: leftPad - 12, y1: yTopCord, x2: W - rightPad + 8, y2: yTopCord, stroke: COLORS.axis, "stroke-width": 3, "stroke-linecap": "round" }));
    svg.appendChild(el("line", { x1: leftPad - 12, y1: yBotCord, x2: W - rightPad + 8, y2: yBotCord, stroke: COLORS.axis, "stroke-width": 3, "stroke-linecap": "round" }));

    // Subtle group brackets on top
    const brackets = [
      { x1: 0, x2: 3, label: "KH0118 Group 2 (#8–#11)" },
      { x1: 4, x2: 8, label: "KH0118 Group 3 (#12–#16)" },
      { x1: 9, x2: 9, label: "G4.1" },
    ];
    brackets.forEach((b) => {
      const bx1 = leftPad + b.x1 * colW + 8;
      const bx2 = leftPad + (b.x2 + 1) * colW - 8;
      svg.appendChild(el("line", { x1: bx1, y1: 22, x2: bx2, y2: 22, stroke: COLORS.grid, "stroke-width": 1.2 }));
      svg.appendChild(el("text", { x: (bx1 + bx2) / 2, y: 15, "text-anchor": "middle", fill: COLORS.faint, "font-size": 10 }, b.label));
    });

    const nodeGroups = [];

    function describeRow(r) {
      const k118 = r.kh0118;
      const k471 = r.kh0471_head;
      const kcs118 = k118.knot_clusters.map((k) => `${k.type_code}×${k.count}(${k.value})`).join(" + ");
      if (r.status === "exact") {
        inspector.innerHTML =
          `<span><strong>Cluster ${r.cluster} (KH0118 #${k118.ordinal} &harr; KH0471 #${k471.ordinal}):</strong> Exact four-digit match at <strong>${fmtNum(k118.value)}</strong> (both white, verso, S-ply). Seven dyed followers sum to ${fmtNum(r.follower_sum)} (${r.broken_followers} broken).</span>` +
          `<span class="fig-inspector-meta">CORD_ID ${k118.cord_id} &harr; ${k471.cord_id}</span>`;
      } else if (r.status === "swap") {
        inspector.innerHTML =
          `<span><strong>Cluster ${r.cluster} (#${k118.ordinal} &harr; #${k471.ordinal}):</strong> Single decimal-tier swap: <code>3102</code> vs. <code>3012</code> (identical thousands and units; single knot shifted between 100s and 10s).</span>` +
          `<span class="fig-inspector-meta">KH0118: ${kcs118}</span>`;
      } else {
        inspector.innerHTML =
          `<span><strong>Cluster ${r.cluster} (#${k118.ordinal} &harr; #${k471.ordinal}):</strong> Physically broken stub on KH0471 (<code>${k471.length} cm</code>, no surviving knot rows). Reconstructed value from KH0118: <strong>${fmtNum(k118.value)}</strong>.</span>` +
          `<span class="fig-inspector-meta">CORD_ID ${k471.cord_id} &middot; TERMINATION='B'</span>`;
      }
    }

    rows.forEach((r, i) => {
      const cx = leftPad + i * colW + colW * 0.5;
      const g = el("g", { class: "interactive-node", tabindex: "0" });

      const strokeColor =
        r.status === "exact" ? COLORS.mineral : r.status === "swap" ? COLORS.ochre : COLORS.sky;
      const fillBg =
        r.status === "exact" ? COLORS.mineralSoft : r.status === "swap" ? COLORS.ochreSoft : COLORS.skySoft;

      // Hover column highlight
      const bgHover = el("rect", {
        x: leftPad + i * colW + 3,
        y: 30,
        width: colW - 6,
        height: H - 36,
        rx: 5,
        fill: COLORS.panelBg,
        opacity: 0,
      });
      g.appendChild(bgHover);

      // Top hanging cord segment
      g.appendChild(el("line", { x1: cx, y1: yTopCord, x2: cx, y2: yTopVal - 15, stroke: COLORS.cordStroke, "stroke-width": 2 }));
      g.appendChild(el("text", { x: cx + 6, y: yTopCord + 14, fill: COLORS.faint, "font-size": 9.5, "font-family": "JetBrains Mono, monospace" }, `#${r.kh0118.ordinal}`));

      // Top value pill
      g.appendChild(el("rect", { x: cx - 27, y: yTopVal - 14, width: 54, height: 24, rx: 4, fill: "#fff", stroke: strokeColor, "stroke-width": 1.3 }));
      g.appendChild(el("text", { x: cx, y: yTopVal + 2, "text-anchor": "middle", fill: COLORS.ink, "font-size": 11.5, "font-weight": 600, "font-family": "JetBrains Mono, monospace" }, String(r.kh0118.value)));

      // Connecting alignment line
      g.appendChild(
        el("line", {
          x1: cx,
          y1: yTopVal + 10,
          x2: cx,
          y2: yBotVal - 14,
          stroke: strokeColor,
          "stroke-width": 1.6,
          "stroke-dasharray": r.status === "reconstructed" ? "4 3" : null,
        })
      );

      // Mid status badge
      const midY = (yTopVal + yBotVal) / 2;
      const badgeTxt =
        r.status === "exact" ? "Exact" : r.status === "swap" ? "100↔10" : "Reconst.";
      g.appendChild(el("rect", { x: cx - 26, y: midY - 10, width: 52, height: 19, rx: 9.5, fill: fillBg, stroke: strokeColor, "stroke-width": 0.8 }));
      g.appendChild(el("text", { x: cx, y: midY + 3, "text-anchor": "middle", fill: COLORS.ink, "font-size": 9.5, "font-weight": 500 }, badgeTxt));

      // Bottom value pill (KH0471 header)
      const isBroken = r.status === "reconstructed";
      g.appendChild(
        el("rect", {
          x: cx - 27,
          y: yBotVal - 14,
          width: 54,
          height: 24,
          rx: 4,
          fill: isBroken ? COLORS.skySoft : "#fff",
          stroke: strokeColor,
          "stroke-width": 1.3,
          "stroke-dasharray": isBroken ? "3 2" : null,
        })
      );
      g.appendChild(
        el(
          "text",
          {
            x: cx,
            y: yBotVal + 2,
            "text-anchor": "middle",
            fill: isBroken ? COLORS.secondary : COLORS.ink,
            "font-size": isBroken ? 10 : 11.5,
            "font-weight": 600,
            "font-family": "JetBrains Mono, monospace",
          },
          isBroken ? "broken" : String(r.kh0471_head.value)
        )
      );

      // Header cord + miniature 7-cord dyed cluster hanging below bottom primary cord
      const headX = cx - 22;
      g.appendChild(el("line", { x1: cx, y1: yBotVal + 10, x2: cx, y2: yBotCord, stroke: strokeColor, "stroke-width": 1.5 }));
      g.appendChild(
        el("line", {
          x1: headX,
          y1: yBotCord,
          x2: headX,
          y2: isBroken ? yBotCord + 18 : yBotCord + 42,
          stroke: isBroken ? COLORS.sky : COLORS.ink,
          "stroke-width": 2,
          "stroke-dasharray": isBroken ? "2 2" : null,
        })
      );
      r.kh0471_followers.forEach((f, fi) => {
        const fx = headX + 7 + fi * 6.2;
        const flen = f.termination === "B" ? 19 : 36;
        g.appendChild(
          el("line", {
            x1: fx,
            y1: yBotCord,
            x2: fx,
            y2: yBotCord + flen,
            stroke: f.color_hex || COLORS.barMuted,
            "stroke-width": 1.7,
            "stroke-opacity": 0.9,
          })
        );
        if (f.termination === "B") {
          g.appendChild(el("circle", { cx: fx, cy: yBotCord + flen, r: 1.5, fill: COLORS.clay }));
        }
      });

      g.appendChild(
        el("text", { x: cx, y: yBotCord + 56, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10 }, `Cl ${r.cluster} (#${r.kh0471_head.ordinal})`)
      );

      g.addEventListener("mouseenter", () => {
        nodeGroups.forEach((ng) => ng.bg.setAttribute("opacity", "0"));
        bgHover.setAttribute("opacity", "1");
        describeRow(r);
      });
      g.addEventListener("click", () => {
        nodeGroups.forEach((ng) => ng.bg.setAttribute("opacity", "0"));
        bgHover.setAttribute("opacity", "1");
        describeRow(r);
      });
      g.addEventListener("focus", () => {
        nodeGroups.forEach((ng) => ng.bg.setAttribute("opacity", "0"));
        bgHover.setAttribute("opacity", "1");
        describeRow(r);
      });

      nodeGroups.push({ g, bg: bgHover });
      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     3. Figure 2: Physical Knot Heights (START_POS cm) on KH0471 Cl 11-12
     ------------------------------------------------------------------------ */
  function renderFig2(data) {
    const wrap = document.getElementById("fig2Container");
    const inspector = document.getElementById("fig2Inspector");
    if (!wrap) return;

    const rows = data.berlin_cl_11_12;
    const W = 860;
    const H = 370;
    const leftPad = 86;
    const rightPad = 24;
    const topPad = 48;
    const botPad = 68;
    const plotH = H - topPad - botPad;
    const colW = (W - leftPad - rightPad) / 10;
    const maxCm = 30;
    const yScale = (cm) => topPad + (Math.min(cm, maxCm) / maxCm) * plotH;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Physical knot heights on KH0471 Clusters 11 and 12" });

    // Decimal tier bands
    const bands = [
      { lo: 5.5, hi: 6.5, label: "1000s", sub: "5.5–6.5 cm", fill: "#f2f0e8" },
      { lo: 11.0, hi: 12.5, label: "100s", sub: "11–12.5 cm", fill: "#f2f0e8" },
      { lo: 18.0, hi: 19.0, label: "10s", sub: "18–19 cm", fill: "#f7e7df" },
      { lo: 24.0, hi: 25.0, label: "1s", sub: "24–25 cm", fill: "#f2f0e8" },
    ];

    bands.forEach((b) => {
      const y1 = yScale(b.lo);
      const y2 = yScale(b.hi);
      svg.appendChild(el("rect", { x: leftPad, y: y1, width: W - leftPad - rightPad, height: Math.max(12, y2 - y1), fill: b.fill }));
      svg.appendChild(el("text", { x: leftPad - 10, y: (y1 + y2) / 2 + 1, "text-anchor": "end", fill: b.label === "10s" ? COLORS.clay : COLORS.secondary, "font-size": 10.5, "font-weight": 600 }, b.label));
      svg.appendChild(el("text", { x: leftPad - 10, y: (y1 + y2) / 2 + 12, "text-anchor": "end", fill: COLORS.faint, "font-size": 9 }, b.sub));
    });

    // Horizontal cm guide lines
    [0, 5, 10, 15, 20, 25, 30].forEach((cm) => {
      const y = yScale(cm);
      svg.appendChild(el("line", { x1: leftPad, y1: y, x2: W - rightPad, y2: y, stroke: cm === 0 ? COLORS.axis : COLORS.grid, "stroke-width": cm === 0 ? 1.8 : 0.8 }));
      if (cm === 0 || cm === 15 || cm === 30) {
        svg.appendChild(el("text", { x: leftPad - 10, y: y + 3.5, "text-anchor": "end", fill: COLORS.faint, "font-size": 9.5 }, `${cm} cm`));
      }
    });

    // Divider between Cl 11 and Cl 12
    const divX = leftPad + 5 * colW;
    svg.appendChild(el("line", { x1: divX, y1: 18, x2: divX, y2: H - botPad + 8, stroke: COLORS.axis, "stroke-width": 1, "stroke-dasharray": "4 3" }));
    svg.appendChild(el("text", { x: leftPad + 2.5 * colW, y: 18, "text-anchor": "middle", fill: COLORS.muted, "font-size": 11, "font-weight": 500 }, "KH0471 Cluster 11 (#81–#85) ↔ KH0118 Group 3"));
    svg.appendChild(el("text", { x: leftPad + 7.5 * colW, y: 18, "text-anchor": "middle", fill: COLORS.muted, "font-size": 11, "font-weight": 500 }, "KH0471 Cluster 12 (#86–#90) ↔ KH0118 Group 4"));

    const hovers = [];
    function describeCord(r) {
      const k471 = r.kh0471;
      const k118 = r.kh0118;
      const kcs = k471.knot_clusters.length
        ? k471.knot_clusters.map((k) => `${k.type_code}×${k.count} @ ${k.start_pos} cm`).join(", ")
        : "no surviving knots";
      if (r.status === "okr_error") {
        inspector.innerHTML =
          `<span><strong>OKR Error &middot; Cord #${k471.ordinal}:</strong> ${r.error_note}</span>` +
          `<span class="fig-inspector-meta">CORD_ID ${k471.cord_id} &middot; ${kcs}</span>`;
      } else if (r.status === "exact") {
        inspector.innerHTML =
          `<span><strong>Exact Match &middot; Cord #${k471.ordinal} &harr; KH0118 #${k118.ordinal}:</strong> Both read <strong>${fmtNum(k118.value)}</strong>. Physical knot heights: ${kcs}.</span>` +
          `<span class="fig-inspector-meta">CORD_ID ${k471.cord_id}</span>`;
      } else {
        inspector.innerHTML =
          `<span><strong>Broken Stub &middot; Cord #${k471.ordinal} (len ${k471.length} cm, ${k471.termination || "—"}):</strong> Surviving upper knots (${kcs}) match the prefix of KH0118 #${k118.ordinal} (<strong>${fmtNum(k118.value)}</strong>).</span>` +
          `<span class="fig-inspector-meta">CORD_ID ${k471.cord_id} &middot; OKR coded ${fmtNum(k471.value)}</span>`;
      }
    }

    rows.forEach((r, i) => {
      const cx = leftPad + i * colW + colW * 0.5;
      const g = el("g", { class: "interactive-node", tabindex: "0" });
      const k471 = r.kh0471;
      const k118 = r.kh0118;
      const accent =
        r.status === "okr_error" ? COLORS.clay : r.status === "exact" ? COLORS.mineral : COLORS.muted;

      const bg = el("rect", {
        x: leftPad + i * colW + 4,
        y: topPad - 18,
        width: colW - 8,
        height: plotH + 74,
        rx: 5,
        fill: r.status === "okr_error" ? COLORS.claySoft : COLORS.panelBg,
        opacity: r.status === "okr_error" ? 0.35 : 0,
      });
      g.appendChild(bg);

      // Column header: KH0118 reference value + KH0471 ordinal
      g.appendChild(el("text", { x: cx, y: topPad - 20, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9 }, `118:${k118.value}`));
      g.appendChild(el("text", { x: cx, y: topPad - 7, "text-anchor": "middle", fill: accent, "font-size": 10.5, "font-weight": 600, "font-family": "JetBrains Mono, monospace" }, `#${k471.ordinal}`));

      // Cord stem down to cord length (capped at 30 cm)
      const isBrk = k471.termination === "B";
      const stemEndCm = k471.length ? Math.min(k471.length, maxCm) : maxCm;
      g.appendChild(
        el("line", {
          x1: cx,
          y1: yScale(0),
          x2: cx,
          y2: yScale(stemEndCm),
          stroke: r.status === "okr_error" ? COLORS.clay : COLORS.cordStroke,
          "stroke-width": r.status === "okr_error" ? 2.2 : 1.7,
          "stroke-dasharray": isBrk ? "3 2" : null,
        })
      );

      // Broken marker cap
      if (isBrk && k471.length <= maxCm) {
        const by = yScale(k471.length);
        g.appendChild(el("line", { x1: cx - 6, y1: by, x2: cx + 6, y2: by, stroke: COLORS.clay, "stroke-width": 1.6 }));
        g.appendChild(el("text", { x: cx, y: by + 11, "text-anchor": "middle", fill: COLORS.faint, "font-size": 8.5 }, `brk ${k471.length}cm`));
      }

      // Knot clusters along cord
      k471.knot_clusters.forEach((kc) => {
        if (kc.start_pos === null) return;
        const ky = yScale(kc.start_pos);
        const isErrKnot =
          (k471.ordinal === 82 && Math.abs(kc.start_pos - 18.5) < 0.5) ||
          (k471.ordinal === 87 && Math.abs(kc.start_pos - 19.0) < 0.5);

        if (isErrKnot) {
          g.appendChild(el("circle", { cx, cy: ky, r: 9.5, fill: COLORS.claySoft, stroke: COLORS.clay, "stroke-width": 1.5 }));
        }
        g.appendChild(
          el("circle", {
            cx,
            cy: ky,
            r: isErrKnot ? 4.8 : 3.8,
            fill: isErrKnot ? COLORS.clay : r.status === "exact" ? COLORS.mineral : COLORS.secondary,
            stroke: "#fff",
            "stroke-width": 1,
          })
        );
        const label = kc.type_code === "L" ? `L(${kc.value})` : `${kc.type_code}×${kc.count}`;
        g.appendChild(
          el(
            "text",
            {
              x: cx + (isErrKnot ? 13 : 8),
              y: ky + 3,
              fill: isErrKnot ? COLORS.clay : COLORS.muted,
              "font-size": 8.8,
              "font-weight": isErrKnot ? 600 : 400,
              "font-family": "JetBrains Mono, monospace",
            },
            label
          )
        );
      });

      // Bottom summary label
      const footY = H - botPad + 22;
      g.appendChild(
        el(
          "text",
          {
            x: cx,
            y: footY,
            "text-anchor": "middle",
            fill: COLORS.faint,
            "font-size": 9,
            "font-family": "JetBrains Mono, monospace",
          },
          `OKR: ${k471.value ?? "—"}`
        )
      );
      const verdictTxt =
        r.status === "okr_error"
          ? `→ ${r.cm_implied}`
          : r.status === "exact"
          ? `${k471.value} exact`
          : k471.value
          ? "prefix ok"
          : "3 cm stub";
      g.appendChild(
        el(
          "text",
          {
            x: cx,
            y: footY + 15,
            "text-anchor": "middle",
            fill: accent,
            "font-size": 9.5,
            "font-weight": 600,
          },
          verdictTxt
        )
      );

      const activate = () => {
        hovers.forEach((h) => h.bg.setAttribute("opacity", h.isErr ? "0.28" : "0"));
        bg.setAttribute("opacity", r.status === "okr_error" ? "0.62" : "0.95");
        describeCord(r);
      };
      g.addEventListener("mouseenter", activate);
      g.addEventListener("click", activate);
      g.addEventListener("focus", activate);
      hovers.push({ bg, isErr: r.status === "okr_error" });
      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     4. Figure 3: Inkawasi 21-Group Reconciliation (with interactive filter!)
     ------------------------------------------------------------------------ */
  function renderFig3(data) {
    const wrap = document.getElementById("fig3Container");
    const inspector = document.getElementById("fig3Inspector");
    const legend = document.getElementById("fig3Legend");
    if (!wrap) return;

    const groups = data.inkawasi_groups;
    const W = 860;
    const H = 352;
    const leftPad = 56;
    const rightPad = 20;
    const topPad = 28;
    const botPad = 84;
    const plotW = W - leftPad - rightPad;
    const plotH = H - topPad - botPad;
    const maxVal = 4600;
    const yScale = (v) => topPad + plotH - (v / maxVal) * plotH;
    const step = plotW / groups.length;
    const barW = Math.min(26, step * 0.64);

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Inkawasi 21-group sum reconciliation" });

    // Hatch pattern for broken/untied shortfall cap
    const defs = el("defs");
    const pat = el("pattern", { id: "shortfallHatch", width: 5, height: 5, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
    pat.appendChild(el("line", { x1: 0, y1: 0, x2: 0, y2: 5, stroke: COLORS.clay, "stroke-width": 1.4, "stroke-opacity": 0.55 }));
    defs.appendChild(pat);
    svg.appendChild(defs);

    // Horizontal Y grid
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
    function describeGroup(g) {
      const cordList = g.kh0517_cords.map((c) => (c.value !== null ? c.value : "brk")).join(" + ");
      const kh514Str = g.kh0514_val !== null ? ` &amp; KH0514 #${g.kh0514_ord} = ${fmtNum(g.kh0514_val)}` : "";
      inspector.innerHTML =
        `<span><strong>Group ${g.group} (KH0517 sum = ${fmtNum(g.kh0517_sum)} vs. KH0502 #${g.kh0502_ord} = ${fmtNum(g.kh0502_val)}${kh514Str}):</strong> ${g.note}</span>` +
        `<span class="fig-inspector-meta">Cords: ${cordList}</span>`;
    }

    groups.forEach((g, i) => {
      const cx = leftPad + i * step + step * 0.5;
      const bx = cx - barW / 2;
      const fill = colorByStatus[g.status] || COLORS.barMuted;
      const node = el("g", { class: "interactive-node", "data-status": g.status, tabindex: "0" });

      // Divider note before G22
      if (g.group === 22) {
        const dx = leftPad + i * step;
        svg.appendChild(el("line", { x1: dx, y1: topPad, x2: dx, y2: topPad + plotH, stroke: COLORS.axis, "stroke-width": 1, "stroke-dasharray": "3 3" }));
        svg.appendChild(el("text", { x: dx - 4, y: topPad + 12, "text-anchor": "end", fill: COLORS.faint, "font-size": 9 }, "G21 divider"));
      }

      // If target > sum (broken/untied shortfall), show hatched gap cap
      if (g.target_val && g.target_val > g.kh0517_sum && g.status === "broken_untied") {
        const yTop = yScale(g.target_val);
        const ySum = yScale(g.kh0517_sum);
        node.appendChild(el("rect", { x: bx, y: yTop, width: barW, height: ySum - yTop, fill: "url(#shortfallHatch)", stroke: COLORS.clay, "stroke-width": 0.8, "stroke-dasharray": "2 2" }));
      }

      // Main KH0517 sum bar
      const yBar = yScale(g.kh0517_sum);
      const hBar = yScale(0) - yBar;
      node.appendChild(el("rect", { x: bx, y: yBar, width: barW, height: hBar, rx: 2, fill, "fill-opacity": 0.86 }));

      // Crisp horizontal ink cap marking KH0502/KH0514 leader target
      if (g.target_val) {
        const yt = yScale(g.target_val);
        node.appendChild(el("line", { x1: bx - 2.5, y1: yt, x2: bx + barW + 2.5, y2: yt, stroke: COLORS.ink, "stroke-width": 1.8 }));
      }

      // Value label cleanly above taller of bar top or horizontal ink cap
      const topVal = Math.max(g.kh0517_sum, g.target_val || 0);
      node.appendChild(
        el(
          "text",
          {
            x: cx,
            y: yScale(topVal) - 9,
            "text-anchor": "middle",
            fill: g.status === "exact" ? COLORS.secondary : fill,
            "font-size": 8.5,
            "font-weight": g.status === "exact" ? 500 : 600,
            "font-family": "JetBrains Mono, monospace",
            style: "paint-order:stroke;stroke:#ffffff;stroke-width:3px;stroke-linejoin:round;",
          },
          g.status === "exact"
            ? String(g.kh0517_sum)
            : g.diff > 0
            ? `+${g.diff}`
            : String(g.diff)
        )
      );

      // X-axis group label
      node.appendChild(el("text", { x: cx, y: topPad + plotH + 16, "text-anchor": "middle", fill: COLORS.muted, "font-size": 9.5 }, `G${g.group}`));

      node.addEventListener("mouseenter", () => describeGroup(g));
      node.addEventListener("click", () => describeGroup(g));
      node.addEventListener("focus", () => describeGroup(g));

      barNodes.push(node);
      svg.appendChild(node);
    });

    // Coverage range bars along bottom with ample breathing room
    const ySpan = topPad + plotH + 34;
    svg.appendChild(el("line", { x1: leftPad + 4, y1: ySpan, x2: W - rightPad - 4, y2: ySpan, stroke: COLORS.mineral, "stroke-width": 2 }));
    svg.appendChild(el("text", { x: leftPad + 4, y: ySpan + 14, fill: COLORS.muted, "font-size": 9.5 }, "KH0502 (UR266) spans all 21 groups (G1–G22)"));

    const g5X = leftPad + 4 * step + 4;
    svg.appendChild(el("line", { x1: g5X, y1: ySpan + 24, x2: W - rightPad - 4, y2: ySpan + 24, stroke: COLORS.ink, "stroke-width": 1.6 }));
    svg.appendChild(el("text", { x: g5X, y: ySpan + 38, fill: COLORS.muted, "font-size": 9.5 }, "KH0514 (UR275) parallel overlap begins at G5 (Cl 1–17)"));

    // Interactive filter pills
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
            const match = filter === "all" || n.dataset.status === filter;
            n.style.opacity = match ? "1" : "0.14";
          });
        });
      });
    }

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     5. Figure 4: KH0514 Level-2 Subsidiary Residual Closure Plot
     ------------------------------------------------------------------------ */
  function renderFig4(data) {
    const wrap = document.getElementById("fig4Container");
    const inspector = document.getElementById("fig4Inspector");
    if (!wrap) return;

    const rows = data.inkawasi_closure;
    const W = 860;
    const rowH = 24;
    const topPad = 24;
    const botPad = 48;
    const H = topPad + rows.length * rowH + botPad;
    const leftPad = 128;
    const rightPad = 196;
    const plotW = W - leftPad - rightPad;

    const minX = -48;
    const maxX = 8;
    const xScale = (v) => leftPad + ((v - minX) / (maxX - minX)) * plotW;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "KH0514 accounting closure residuals before and after Level-2 subsidiaries" });

    // Vertical grid & zero closure line
    [-40, -30, -20, -10, 0].forEach((v) => {
      const x = xScale(v);
      svg.appendChild(
        el("line", {
          x1: x,
          y1: topPad - 6,
          x2: x,
          y2: H - botPad,
          stroke: v === 0 ? COLORS.mineral : COLORS.grid,
          "stroke-width": v === 0 ? 1.8 : 0.9,
          "stroke-dasharray": v === 0 ? null : "3 3",
        })
      );
      svg.appendChild(
        el(
          "text",
          {
            x,
            y: H - botPad + 16,
            "text-anchor": "middle",
            fill: v === 0 ? COLORS.mineral : COLORS.faint,
            "font-size": 10,
            "font-weight": v === 0 ? 600 : 400,
          },
          v === 0 ? "0 (exact)" : String(v)
        )
      );
    });

    svg.appendChild(el("text", { x: leftPad + plotW / 2, y: H - 8, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Accounting residual: (followers + subsidiaries) − cluster leader"));

    function describeClosure(r) {
      const subsTxt = r.l2_subs.length
        ? r.l2_subs.map((s) => `${s.full_color || "?"}=${s.value ?? "brk"}${s.termination === "B" ? "[brk]" : ""}`).join(", ")
        : "none";
      inspector.innerHTML =
        `<span><strong>KH0514 Cluster ${r.cluster} (leader #${r.leader_ord} = ${fmtNum(r.leader_val)}):</strong> L1 followers = <code>${fmtNum(r.l1_followers_sum)}</code> (residual <code>${r.res_before}</code>); L2 subsidiaries = <code>+${fmtNum(r.l2_subs_sum)}</code> &rarr; residual <strong>${r.res_after}</strong>.</span>` +
        `<span class="fig-inspector-meta">L2 subs: ${subsTxt}</span>`;
    }

    rows.forEach((r, i) => {
      const cy = topPad + i * rowH + rowH * 0.5;
      const g = el("g", { class: "interactive-node", tabindex: "0" });

      if (i % 2 === 1) {
        g.appendChild(el("rect", { x: 4, y: cy - rowH / 2, width: W - 8, height: rowH, fill: COLORS.panelBg }));
      }

      // Cluster label left
      g.appendChild(
        el("text", { x: 12, y: cy + 3.5, fill: COLORS.ink, "font-size": 11, "font-weight": 500 }, `Cl ${r.cluster} (${fmtNum(r.leader_val)})`)
      );

      const xBefore = xScale(r.res_before);
      const xAfter = xScale(r.res_after);
      const moved = r.res_before !== r.res_after;

      // Connecting shift arrow if L2 subsidiaries moved the residual
      if (moved) {
        g.appendChild(el("line", { x1: xBefore, y1: cy, x2: xAfter, y2: cy, stroke: COLORS.mineral, "stroke-width": 1.8 }));
        g.appendChild(el("circle", { cx: xBefore, cy, r: 3.6, fill: COLORS.barMuted }));
      }

      // Final point
      const finalColor = r.res_after === 0 ? COLORS.mineral : r.has_broken_l2 ? COLORS.clay : COLORS.ochre;
      g.appendChild(el("circle", { cx: xAfter, cy, r: 4.5, fill: finalColor, stroke: "#fff", "stroke-width": 1 }));

      // Right annotation
      let noteTxt = "0 (exact closure)";
      if (moved && r.res_after === 0) {
        noteTxt = `${r.res_before} → 0 (+${r.l2_subs_sum} L2 sub)`;
      } else if (r.res_after !== 0 && r.has_broken_l2) {
        noteTxt = moved
          ? `${r.res_before} → ${r.res_after > 0 ? "+" : ""}${r.res_after} (broken L2 stub)`
          : `${r.res_after} (broken KB/MB L2 stub)`;
      } else if (r.res_after !== 0) {
        noteTxt = `${r.res_after}`;
      }

      g.appendChild(
        el(
          "text",
          {
            x: W - rightPad + 14,
            y: cy + 3.5,
            fill: finalColor === COLORS.mineral ? COLORS.secondary : finalColor,
            "font-size": 10.5,
            "font-family": "JetBrains Mono, monospace",
          },
          noteTxt
        )
      );

      g.addEventListener("mouseenter", () => describeClosure(r));
      g.addEventListener("click", () => describeClosure(r));
      g.addEventListener("focus", () => describeClosure(r));
      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     6. Figure 5A & 5B: Statistical Significance Ladder & 200k Shuffle Hist
     ------------------------------------------------------------------------ */
  function renderFig5(data) {
    // 5A: Significance Ladder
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
      const H = 296;
      const leftPad = 186;
      const rightPad = 26;
      const topPad = 34;
      const botPad = 44;
      const plotW = W - leftPad - rightPad;
      const plotH = H - topPad - botPad;
      const maxX = 25;
      const xScale = (v) => leftPad + (v / maxX) * plotW;

      const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Significance ladder across sweeps" });

      // X grid
      [0, 5, 10, 15, 20, 25].forEach((v) => {
        const x = xScale(v);
        svg.appendChild(el("line", { x1: x, y1: topPad, x2: x, y2: H - botPad, stroke: COLORS.grid, "stroke-width": 0.9 }));
        svg.appendChild(el("text", { x, y: H - botPad + 16, "text-anchor": "middle", fill: COLORS.faint, "font-size": 10 }, String(v)));
      });
      svg.appendChild(el("text", { x: leftPad + plotW / 2, y: H - 6, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Statistical surprise: −log₁₀(p)  [higher = stronger]"));

      // 53.17M Bonferroni threshold line (-log10(0.01/53174952) = 9.73)
      const gateX = xScale(9.73);
      svg.appendChild(el("line", { x1: gateX, y1: topPad - 8, x2: gateX, y2: H - botPad, stroke: COLORS.clay, "stroke-width": 1.3, "stroke-dasharray": "4 3" }));
      svg.appendChild(el("text", { x: gateX, y: topPad - 13, "text-anchor": "middle", fill: COLORS.clay, "font-size": 9.5, "font-weight": 600 }, "53.17M Bonf. gate (9.73)"));

      const haloStyle = "paint-order:stroke;stroke:#ffffff;stroke-width:4.5px;stroke-linejoin:round;";
      const rowStep = plotH / items.length;
      items.forEach((it, i) => {
        const cy = topPad + i * rowStep + rowStep * 0.5;
        svg.appendChild(el("text", { x: leftPad - 12, y: cy - 2, "text-anchor": "end", fill: COLORS.ink, "font-size": 11, "font-weight": it.kind === "discovery" ? 600 : 500 }, it.label));
        svg.appendChild(el("text", { x: leftPad - 12, y: cy + 12, "text-anchor": "end", fill: COLORS.faint, "font-size": 9.2 }, shortSubs[it.id] || it.sublabel));

        const xRaw = xScale(it.raw_neglog10);
        if (it.kind === "null") {
          svg.appendChild(el("rect", { x: leftPad, y: cy - 7, width: xRaw - leftPad, height: 14, rx: 2, fill: COLORS.barMuted, "fill-opacity": 0.45 }));
          svg.appendChild(
            el(
              "text",
              {
                x: xRaw + 6,
                y: cy + 3.5,
                fill: COLORS.muted,
                "font-size": 9.5,
                "font-family": "JetBrains Mono, monospace",
                style: haloStyle,
              },
              `raw ${it.raw_str} (Bonf 1)`
            )
          );
        } else {
          const xBonf = xScale(it.bonf_neglog10);
          svg.appendChild(el("line", { x1: xBonf, y1: cy, x2: xRaw, y2: cy, stroke: COLORS.clay, "stroke-width": 1.8, "stroke-dasharray": "3 2" }));
          svg.appendChild(el("circle", { cx: xRaw, cy, r: 4, fill: COLORS.clay }));
          svg.appendChild(el("rect", { x: leftPad, y: cy - 8, width: xBonf - leftPad, height: 16, rx: 2, fill: COLORS.mineral }));
          svg.appendChild(el("text", { x: leftPad + 7, y: cy + 3.5, fill: "#fff", "font-size": 9.5, "font-weight": 600, "font-family": "JetBrains Mono, monospace" }, `Bonf ${it.bonf_str}`));
          svg.appendChild(
            el(
              "text",
              {
                x: xRaw - 4,
                y: cy - 11,
                "text-anchor": "end",
                fill: COLORS.clay,
                "font-size": 9.2,
                "font-family": "JetBrains Mono, monospace",
                style: haloStyle,
              },
              `raw ${it.raw_str}`
            )
          );
        }
      });

      wrapA.innerHTML = "";
      wrapA.appendChild(svg);
    }

    // 5B: 200,000-shuffle boundary randomization log histogram
    const wrapB = document.getElementById("fig5bContainer");
    if (wrapB) {
      const sh = data.boundary_shuffles;
      const W = 400;
      const H = 290;
      const leftPad = 52;
      const rightPad = 18;
      const topPad = 34;
      const botPad = 42;
      const plotW = W - leftPad - rightPad;
      const plotH = H - topPad - botPad;

      const bins = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
      const maxLog = 5.6; // ~400,000
      const yLog = (count) => {
        if (!count) return topPad + plotH;
        return topPad + plotH - (Math.log10(count + 0.5) / maxLog) * plotH;
      };
      const step = plotW / bins.length;
      const barW = step * 0.62;

      const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "200,000-shuffle boundary randomization histogram" });

      [1, 10, 100, 1000, 10000, 100000].forEach((v) => {
        const y = yLog(v);
        svg.appendChild(el("line", { x1: leftPad, y1: y, x2: W - rightPad, y2: y, stroke: COLORS.grid, "stroke-width": 0.8 }));
        const lbl = v >= 1000 ? `${v / 1000}k` : String(v);
        svg.appendChild(el("text", { x: leftPad - 7, y: y + 3.5, "text-anchor": "end", fill: COLORS.faint, "font-size": 9.5 }, lbl));
      });
      svg.appendChild(el("line", { x1: leftPad, y1: topPad + plotH, x2: W - rightPad, y2: topPad + plotH, stroke: COLORS.axis, "stroke-width": 1.2 }));

      // Zero-hit desert annotation
      const zeroX1 = leftPad + 4 * step;
      const zeroX2 = leftPad + 10.5 * step;
      svg.appendChild(el("rect", { x: zeroX1, y: topPad + 18, width: zeroX2 - zeroX1, height: plotH - 22, fill: COLORS.panelBg, stroke: COLORS.grid, "stroke-dasharray": "3 3" }));
      svg.appendChild(el("text", { x: (zeroX1 + zeroX2) / 2, y: topPad + plotH * 0.52, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10, "font-weight": 500 }, "0 / 200,000 trials"));
      svg.appendChild(el("text", { x: (zeroX1 + zeroX2) / 2, y: topPad + plotH * 0.52 + 13, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9.5 }, "ever reached ≥ 4 hits"));

      bins.forEach((b, i) => {
        const cx = leftPad + i * step + step * 0.5;
        const cnt = sh.histogram[String(b)] || sh.histogram[b] || 0;
        if (cnt > 0) {
          const y = yLog(cnt);
          svg.appendChild(el("rect", { x: cx - barW / 2, y, width: barW, height: topPad + plotH - y, rx: 2, fill: COLORS.barMuted, "fill-opacity": 0.78 }));
          svg.appendChild(el("text", { x: cx, y: y - 5, "text-anchor": "middle", fill: COLORS.secondary, "font-size": 8.5, "font-family": "JetBrains Mono, monospace" }, cnt >= 1000 ? `${Math.round(cnt / 1000)}k` : String(cnt)));
        }
        svg.appendChild(el("text", { x: cx, y: topPad + plotH + 15, "text-anchor": "middle", fill: b === 11 ? COLORS.clay : COLORS.faint, "font-size": 9.5, "font-weight": b === 11 ? 700 : 400 }, String(b)));
      });

      // Observed beacon at 11
      const obsX = leftPad + 11 * step + step * 0.5;
      svg.appendChild(el("line", { x1: obsX, y1: topPad + 8, x2: obsX, y2: topPad + plotH, stroke: COLORS.clay, "stroke-width": 2 }));
      svg.appendChild(el("circle", { cx: obsX, cy: topPad + 10, r: 5, fill: COLORS.clay }));
      svg.appendChild(el("text", { x: obsX - 8, y: topPad + 13, "text-anchor": "end", fill: COLORS.clay, "font-size": 10.5, "font-weight": 600 }, "Observed: 11 / 17"));

      svg.appendChild(el("text", { x: leftPad + plotW / 2, y: H - 6, "text-anchor": "middle", fill: COLORS.muted, "font-size": 10.5 }, "Exact 4-digit group-sum matches to KH0502"));

      wrapB.innerHTML = "";
      wrapB.appendChild(svg);
    }
  }

  /* ------------------------------------------------------------------------
     7. Figure 6: 99-Minute Multi-Agent Swimlane Timeline
     ------------------------------------------------------------------------ */
  function renderFig6() {
    const wrap = document.getElementById("fig6Container");
    const inspector = document.getElementById("fig6Inspector");
    if (!wrap) return;

    const W = 860;
    const H = 266;
    const leftPad = 148;
    const rightPad = 24;
    const topPad = 42;
    const botPad = 36;
    const plotW = W - leftPad - rightPad;

    // 22:38 UTC (0 min) -> 00:18 UTC (100 min)
    const xMin = (m) => leftPad + (m / 100) * plotW;

    const lanes = [
      { name: "Gemini 4 Neon", sub: "Steerer & board", y: topPad + 24 },
      { name: "Neon Subagents", sub: "Archival & red-team", y: topPad + 86 },
      { name: "GPT-6.3-Astra", sub: "Headless codex @ max", y: topPad + 154 },
    ];

    const bars = [
      { lane: 0, m1: 0, m2: 99, label: "Coordination, SQLite audits & Steerer overrides", color: "#d8d5ca" },
      { lane: 1, m1: 6, m2: 24, label: "KHP-02 Bench", color: COLORS.sky },
      { lane: 1, m1: 6, m2: 33, label: "KHP-03 80 JSONs", color: COLORS.sky, dy: 14 },
      { lane: 1, m1: 25, m2: 52, label: "KHP-04/B + 03B", color: COLORS.sky },
      { lane: 1, m1: 83, m2: 99, label: "KHP-07B Red-Team", color: COLORS.clay },
      { lane: 2, m1: 6, m2: 27, label: "KHP-01 OKR", color: COLORS.mineral },
      { lane: 2, m1: 28, m2: 54, label: "KHP-05 5-Mode", color: COLORS.mineral },
      { lane: 2, m1: 55, m2: 97, label: "KHP-06A (287M)", color: COLORS.mineral },
      { lane: 2, m1: 55, m2: 82, label: "KHP-06B (604×604)", color: COLORS.olive, dy: 15 },
    ];

    const milestones = [
      { m: 24, lane: 2, title: "23:02 UTC · Live Mid-Run Board Sync", body: "astra-okr polled board.py mid-run and absorbed KHP-02's KH0242 exclusion into a revised Top 15 valley priority handoff." },
      { m: 33, lane: 2, title: "23:11 UTC · Cross-Model Peer-Review Catch", body: "astra-matcher caught KH0326 cord 3021791 (NUM_TURNS=0 vs knot_value_type=6). Neon verified in SQLite and neon-bench patched santa_valley_1670.json in 3m 55s." },
      { m: 55, lane: 0, title: "23:33 UTC · Steerer Override of Calibration HOLD", body: "Astra placed KHP-06 on hold over Santa's 3-feature floor (p=0.001775) despite 49/49 passing tests. Neon overrode the hold, resumed Astra on KHP-06A, and spawned astra-k2k on KHP-06B." },
      { m: 60, lane: 2, title: "23:38 UTC · Astra vs. Astra Coverage Catch", body: "astra-k2k caught an empty-classification rule that had dropped 108 pendants of KH0049 and flagged Contreras's Dec 2026 arXiv:2612.08613 preprint." },
      { m: 98, lane: 1, title: "00:16 UTC · Red-Team Confirmation & Errata", body: "neon-redteam-k2k exposed the degenerate 10! head-only floor, confirmed Berlin & Inkawasi at Bonf <= 10^-15, exposed 2 OKR cm-height coding errors, and closed KH0514 via L2 subsidiaries." },
    ];

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "99-minute multi-agent execution timeline" });

    // Time ticks
    [
      [0, "22:38"],
      [22, "23:00"],
      [42, "23:20"],
      [62, "23:40"],
      [82, "00:00"],
      [100, "00:18 UTC"],
    ].forEach(([m, lbl]) => {
      const x = xMin(m);
      svg.appendChild(el("line", { x1: x, y1: topPad - 6, x2: x, y2: H - botPad, stroke: COLORS.grid, "stroke-width": 0.9 }));
      svg.appendChild(el("text", { x, y: H - botPad + 16, "text-anchor": "middle", fill: COLORS.faint, "font-size": 9.5 }, lbl));
    });

    lanes.forEach((l) => {
      svg.appendChild(el("text", { x: 8, y: l.y + 2, fill: COLORS.ink, "font-size": 11.5, "font-weight": 600 }, l.name));
      svg.appendChild(el("text", { x: 8, y: l.y + 15, fill: COLORS.faint, "font-size": 9.5 }, l.sub));
    });

    bars.forEach((b) => {
      const y = lanes[b.lane].y - 8 + (b.dy || 0);
      const x1 = xMin(b.m1);
      const w = Math.max(14, xMin(b.m2) - x1);
      svg.appendChild(el("rect", { x: x1, y, width: w, height: 12, rx: 3, fill: b.color, "fill-opacity": 0.82 }));
      if (w > 66) {
        svg.appendChild(el("text", { x: x1 + 6, y: y + 9, fill: b.lane === 0 ? COLORS.secondary : "#fff", "font-size": 8.5, "font-weight": 500 }, b.label));
      }
    });

    milestones.forEach((ms, idx) => {
      const cx = xMin(ms.m);
      const barTopY = lanes[ms.lane].y - 8;
      const pinY = barTopY - 16;
      const g = el("g", { class: "interactive-node", tabindex: "0" });
      g.appendChild(el("line", { x1: cx, y1: pinY + 7, x2: cx, y2: barTopY, stroke: COLORS.clay, "stroke-width": 1.3 }));
      g.appendChild(el("circle", { cx, cy: pinY, r: 9, fill: COLORS.claySoft, "fill-opacity": 0.9 }));
      g.appendChild(el("circle", { cx, cy: pinY, r: 7, fill: COLORS.clay, stroke: "#fff", "stroke-width": 1.2 }));
      g.appendChild(el("text", { x: cx, y: pinY + 3, "text-anchor": "middle", fill: "#fff", "font-size": 8.8, "font-weight": 700 }, String(idx + 1)));

      const show = () => {
        inspector.innerHTML =
          `<span><strong>${ms.title}:</strong> ${ms.body}</span>` +
          `<span class="fig-inspector-meta">Event ${idx + 1} / 5 &middot; Click or hover numbered markers</span>`;
      };
      g.addEventListener("mouseenter", show);
      g.addEventListener("click", show);
      g.addEventListener("focus", show);
      svg.appendChild(g);
    });

    wrap.innerHTML = "";
    wrap.appendChild(svg);
  }

  /* ------------------------------------------------------------------------
     Bootstrap
     ------------------------------------------------------------------------ */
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
      ["fig1Container", "fig2Container", "fig3Container", "fig4Container", "fig5aContainer"].forEach(
        (id) => {
          const elNode = document.getElementById(id);
          if (elNode) {
            elNode.innerHTML =
              '<p style="font-size:13px;color:#5e5d59;padding:12px 0;">Serve this directory over HTTP (e.g. <code>python3 -m http.server -d site 8080</code>) to render live SQLite-backed figures.</p>';
          }
        }
      );
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
