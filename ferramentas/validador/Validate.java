import java.util.List;
import org.eclipse.emf.common.util.URI;
import org.eclipse.emf.ecore.EPackage;
import org.eclipse.emf.ecore.resource.Resource;
import org.eclipse.emf.ecore.util.EcoreUtil;
import org.eclipse.xtext.resource.XtextResource;
import org.eclipse.xtext.resource.XtextResourceSet;
import org.eclipse.xtext.util.CancelIndicator;
import org.eclipse.xtext.validation.CheckMode;
import org.eclipse.xtext.validation.IResourceValidator;
import org.eclipse.xtext.validation.Issue;
import com.google.inject.Injector;

public class Validate {
    public static void main(String[] a) throws Exception {
        EPackage.Registry.INSTANCE.put(org.sysadl.SysADLPackage.eNS_URI, org.sysadl.SysADLPackage.eINSTANCE);
        Injector inj = new org.sysadl.SysADLStandaloneSetup().createInjectorAndDoEMFRegistration();
        XtextResourceSet rs = inj.getInstance(XtextResourceSet.class);
        Resource r = rs.getResource(URI.createFileURI(new java.io.File(a[0]).getAbsolutePath()), true);
        EcoreUtil.resolveAll(r);
        int n = 0;
        for (Resource.Diagnostic d : r.getErrors()) { System.out.println("ERRO(parse/link) L" + d.getLine() + ": " + d.getMessage()); n++; }
        List<Issue> issues = ((XtextResource) r).getResourceServiceProvider().get(IResourceValidator.class).validate(r, CheckMode.ALL, CancelIndicator.NullImpl);
        for (Issue i : issues) {
            System.out.println(i.getSeverity() + " L" + i.getLineNumber() + ": " + i.getMessage());
            if (i.getSeverity() == org.eclipse.xtext.diagnostics.Severity.ERROR) n++;
        }
        System.out.println("TOTAL ERROS: " + n);
    }
}
