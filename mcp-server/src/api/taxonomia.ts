import { Router, type Request, type Response } from "express";
import { getNormativeCatalog, getNormativeFragment, listNormativeCatalogs } from "../services/normative-catalog-service.js";
import { getSemanticModel, getSemanticCandidate, listSemanticModels, type SemanticVersion } from "../services/sbvr-semantic-service.js";
import { regraSvc } from "../services/regra-service.js";

const router = Router();

router.get("/atores", (_req: Request, res: Response) => {
  const tax = regraSvc.extrairTaxonomia();
  res.json({ atores: tax.atores });
});

router.get("/acoes", (_req: Request, res: Response) => {
  const tax = regraSvc.extrairTaxonomia();
  res.json({ acoes: tax.acoes });
});

router.get("/normativa", (_req: Request, res: Response) => {
  try { res.json({ catalogos: listNormativeCatalogs() }); }
  catch { res.status(503).json({ erro: "Catálogo normativo indisponível" }); }
});

router.get("/normativa/:id", (req: Request, res: Response) => {
  try {
    const catalog = getNormativeCatalog(req.params.id as string);
    if (!catalog) { res.status(404).json({ erro: "Catálogo não encontrado" }); return; }
    res.json(catalog);
  } catch { res.status(503).json({ erro: "Catálogo normativo indisponível" }); }
});

router.get("/normativa/:id/:fragmento", (req: Request, res: Response) => {
  try {
    const fragment = getNormativeFragment(req.params.id as string, req.params.fragmento as string);
    if (!fragment) { res.status(404).json({ erro: "Fragmento não encontrado" }); return; }
    res.json(fragment);
  } catch { res.status(503).json({ erro: "Catálogo normativo indisponível" }); }
});

function semanticVersion(req: Request, res: Response): SemanticVersion | undefined {
  const version=req.query.version;
  if(version===undefined||version==="reg04")return "reg04";
  if(version==="reg11"||version==="reg12")return version;
  res.status(400).json({erro:"version deve ser reg04, reg11 ou reg12"});
  return undefined;
}
router.get("/sbvr", (req: Request, res: Response) => {
  const version=semanticVersion(req,res);if(!version)return;
  try { res.json({ modelos: listSemanticModels(version) }); }
  catch { res.status(503).json({ erro: "Modelo semântico indisponível" }); }
});
router.get("/sbvr/:id", (req: Request,res: Response) => {
  const version=semanticVersion(req,res);if(!version)return;
  try {
    const c=getSemanticModel(req.params.id as string,version);
    if(!c){res.status(404).json({erro:"Modelo semântico não encontrado"});return;}
    res.json(version!=="reg04"?{...c,catalogVersion:version}:c);
  }catch{res.status(503).json({erro:"Modelo semântico indisponível"});}
});
router.get("/sbvr/:id/:candidate", (req: Request,res: Response) => {
  const version=semanticVersion(req,res);if(!version)return;
  try {
    const c=getSemanticCandidate(req.params.id as string,req.params.candidate as string,version);
    if(!c){res.status(404).json({erro:"Candidato semântico não encontrado"});return;}
    res.json(c);
  }catch{res.status(503).json({erro:"Modelo semântico indisponível"});}
});
export default router;
