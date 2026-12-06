import { AllPagesContext } from '../components/AppLink';
import { LoginPage } from './LoginPage';
import { HomePage } from './HomePage';
import { CreatePage } from './CreatePage';
import { GeneratingPage } from './GeneratingPage';
import { EditorPage } from './EditorPage';
import { VaultPage } from './VaultPage';
import { TemplatesPage } from './TemplatesPage';
import { CustomizePage } from './CustomizePage';
import { ExportPage } from './ExportPage';
import { PlansPage } from './PlansPage';

export function AllPages() {
  return (
    <AllPagesContext.Provider value={true}>
      <div className="banner">PAGE 1 · login.html</div>
      <LoginPage />
      <div className="banner">PAGE 2 · home.html</div>
      <HomePage />
      <div className="banner">PAGE 3 · create.html</div>
      <CreatePage />
      <div className="banner">PAGE 4 · generating.html</div>
      <GeneratingPage />
      <div className="banner">PAGE 5 · editor.html</div>
      <EditorPage />
      <div className="banner">PAGE 6 · vault.html</div>
      <VaultPage />
      <div className="banner">PAGE 7 · templates.html</div>
      <TemplatesPage />
      <div className="banner">PAGE 8 · customize.html</div>
      <CustomizePage />
      <div className="banner">PAGE 9 · export.html</div>
      <ExportPage />
      <div className="banner">PAGE 10 · plans.html</div>
      <PlansPage />
    </AllPagesContext.Provider>
  );
}
