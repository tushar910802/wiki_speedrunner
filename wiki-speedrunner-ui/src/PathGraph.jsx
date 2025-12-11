import ForceGraph2D from "react-force-graph-2d";

function PathGraph({ nodes }) {
  if (!nodes || nodes.length === 0) return null;

  const graphData = {
    nodes: nodes.map((n, idx) => ({
      id: idx,
      label: n.title.replace(/_/g, " "),
      url: n.url,
    })),
    links: nodes.slice(0, -1).map((_, idx) => ({
      source: idx,
      target: idx + 1,
    })),
  };

  const handleNodeClick = (node) => {
    if (node.url) {
      window.open(node.url, "_blank", "noopener,noreferrer");
    }
  };

  return (
    <div style={{ height: "420px" }}>
      <ForceGraph2D
        graphData={graphData}
        nodeLabel={(node) => node.label}
        nodeCanvasObject={(node, ctx, globalScale) => {
          const label = node.label;
          const fontSize = 12 / globalScale;
          ctx.font = `${fontSize}px Sans-Serif`;
          const textWidth = ctx.measureText(label).width;
          const bckgDimensions = [textWidth + 16, fontSize + 8];

          ctx.fillStyle = "#111827";
          ctx.beginPath();
          ctx.roundRect(
            node.x - bckgDimensions[0] / 2,
            node.y - bckgDimensions[1] / 2,
            bckgDimensions[0],
            bckgDimensions[1],
            6
          );
          ctx.fill();

          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillStyle = "#e5e7eb";
          ctx.fillText(label, node.x, node.y);
        }}
        linkColor={() => "rgba(148, 163, 184, 0.8)"}
        linkDirectionalArrowLength={6}
        linkDirectionalParticles={1}
        linkDirectionalParticleWidth={2}
        onNodeClick={handleNodeClick}
      />
    </div>
  );
}

export default PathGraph;
