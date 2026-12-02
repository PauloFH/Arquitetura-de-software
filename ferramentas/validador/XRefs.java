import java.util.List;
import org.eclipse.emf.common.util.TreeIterator;
import org.eclipse.emf.common.util.URI;
import org.eclipse.emf.ecore.*;
import org.eclipse.emf.ecore.resource.Resource;
import org.eclipse.emf.ecore.util.EcoreUtil;
import org.eclipse.xtext.nodemodel.ICompositeNode;
import org.eclipse.xtext.nodemodel.util.NodeModelUtils;
import org.eclipse.xtext.resource.XtextResourceSet;

public class XRefs {
    static int line(EObject o) {
        ICompositeNode n = NodeModelUtils.getNode(o);
        return n == null ? -1 : n.getStartLine();
    }
    public static void main(String[] a) throws Exception {
        int ini = Integer.parseInt(a[1]), fim = Integer.parseInt(a[2]);
        EPackage.Registry.INSTANCE.put(org.sysadl.SysADLPackage.eNS_URI, org.sysadl.SysADLPackage.eINSTANCE);
        XtextResourceSet rs = new org.sysadl.SysADLStandaloneSetup().createInjectorAndDoEMFRegistration().getInstance(XtextResourceSet.class);
        Resource r = rs.getResource(URI.createFileURI(new java.io.File(a[0]).getAbsolutePath()), true);
        EcoreUtil.resolveAll(r);
        for (TreeIterator<EObject> it = r.getAllContents(); it.hasNext();) {
            EObject o = it.next();
            int l = line(o);
            if (l < ini || l > fim) continue;
            String txt = NodeModelUtils.getNode(o).getText().trim().replaceAll("\\s+", " ");
            if (txt.length() > 60) txt = txt.substring(0, 60);
            for (EReference ref : o.eClass().getEAllReferences()) {
                if (ref.isContainment() || ref.isContainer() || !o.eIsSet(ref)) continue;
                Object v = o.eGet(ref, true);
                List<?> vs = ref.isMany() ? (List<?>) v : java.util.Collections.singletonList(v);
                for (Object t : vs) {
                    EObject te = (EObject) t;
                    String tgt = te.eIsProxy() ? "PROXY NAO RESOLVIDO " + ((InternalEObject) te).eProxyURI() : "L" + line(te) + " " + te.eClass().getName() + " " + EcoreUtil.getURI(te).fragment();
                    System.out.println("L" + l + " [" + txt + "] ." + ref.getName() + " -> " + tgt);
                }
            }
        }
    }
}
