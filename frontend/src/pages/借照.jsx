import React, { useEffect, useState } from "react";
import { api } from "../api.js";

export default function 借照() {
  const [借照行, set借照行] = useState([]);
  const [入帧, set入帧] = useState([]);
  const [情, set情] = useState(null);
  const [错, set错] = useState("");
  const [新照, set新照] = useState("");
  const 刷 = async () => {
    const [z, f, q] = await Promise.all([
      api("/api/列表/借照"),
      api("/api/列表/入帧簿"),
      api("/api/情览"),
    ]);
    set借照行(z);
    set入帧(f.filter((r) => r.护照号));
    set情(q);
  };
  useEffect(() => { 刷().catch((e) => set错(e.message)); }, []);

  const 跑 = async (path, body) => {
    set错("");
    try {
      const r = await api(path, { method: "POST", body: JSON.stringify(body) });
      if (r.护照号 && r.态 === "有效") set新照(r.护照号);
      await 刷();
    } catch (e) { set错(e.message); }
  };

  const 照列 = 借照行[0] ? Object.keys(借照行[0]) : [];
  return (
    <div className="卡">
      <h2>借照（借容护照）</h2>
      <div className="行">
        <button className="珀" onClick={() => 跑("/api/发借照", {})}>发借照</button>
        <button className="次" onClick={() => 跑("/api/写半照", {})}>写半照(钩子)</button>
        <button className="次" onClick={() => 跑("/api/清半照", {})}>清半照</button>
        <button onClick={刷}>刷新</button>
      </div>
      {新照 && (
        <div className="行">
          <span>新发护照：<b>{新照}</b></span>
          <button onClick={() => 跑("/api/借容灌帧", { 护照号: 新照, 条数: 1 })}>凭照借容1帧</button>
          <button className="次" onClick={() => 跑("/api/销借照", { 护照号: 新照 })}>抽照核销</button>
        </div>
      )}
      {错 && <div className="错">{错}</div>}
      {情 && (
        <ul className="徽">
          <li><b>{情.本环满徽}</b><span>本环满徽</span></li>
          <li><b>{`${情.环已用}/${情.环容量}`}</b><span>本环已用/容量</span></li>
          <li><b>{`${情.邻环已用}/${情.邻环容量}`}</b><span>邻环已用/容量</span></li>
          <li><b>{情.有效借照}</b><span>有效借照</span></li>
          <li><b>{情.借照总数}</b><span>借照总数</span></li>
        </ul>
      )}
      <h3>借照表（缓环仓持照，溢弃策仅旁听）</h3>
      <table>
        <thead><tr>{照列.map((c) => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>
          {借照行.map((r) => (
            <tr key={r.护照号}>{照列.map((c) => <td key={c}>{String(r[c])}</td>)}</tr>
          ))}
        </tbody>
      </table>
      <h3>借容入帧（串联 本环|邻环|护照 可回翻）</h3>
      <table>
        <thead>
          <tr><th>护照号</th><th>环号(落环)</th><th>节点号</th><th>帧号</th><th>序</th><th>态</th></tr>
        </thead>
        <tbody>
          {入帧.map((r) => (
            <tr key={r.帧号}>
              <td>{r.护照号}</td><td>{r.环号}</td><td>{r.节点号}</td>
              <td>{r.帧号}</td><td>{r.序}</td><td>{r.态}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
