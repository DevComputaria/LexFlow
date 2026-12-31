import { Router, type Request, type Response } from "express";
import { getNormativeCatalog, getNormativeFragment, listNormativeCatalogs } from "../services/normative-catalog-service.js";
import { getSemanticModel, getSemanticCandidate, listSemanticModels } from "../services/sbvr-semantic-service.js";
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

router.get("/sbvr", (_req: Request, res: Response) => {
  try { res.json({ modelos: listSemanticModels() }); }
  catch { res.status(503).json({ erro: "Modelo semântico indisponível" }); }
});
router.get("/sbvr/:id", (req: Request,res: Response) => {
  try {
    const c=getSemanticModel(req.params.id as string);
    if(!c){res.status(404).json({erro:"Modelo semântico não encontrado"});return;}
    res.json(c);
  }catch{res.status(503).json({erro:"Modelo semântico indisponível"});}
});
router.get("/sbvr/:id/:candidate", (req: Request,res: Response) => {
  try {
    const c=getSemanticCandidate(req.params.id as string,req.params.candidate as string);
    if(!c){res.status(404).json({erro:"Candidato semântico não encontrado"});return;}
    res.json(c);
  }catch{res.status(503).json({erro:"Modelo semântico indisponível"});}
});
export default router;
