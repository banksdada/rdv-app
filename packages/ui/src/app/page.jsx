import HeroSection from "@/components/site/HeroSection";
import IntroSection from "@/components/site/IntroSection";
import AboutSection from "@/components/site/AboutSection";
import ServicesSection from "@/components/site/ServicesSection";
import PortalShowcase from "@/components/site/PortalShowcase";
import SmarterLearning from "@/components/site/SmarterLearning";
import TasterSection from "@/components/site/TasterSection";
import Testimonials from "@/components/site/Testimonials";

export const metadata = {
  title: "RDV Tutors | Expert Teaching. Smarter Learning. Better Results.",
  description:
    "Affordable online tuition from PhD-qualified GCSE examiners. KS2 to KS5, GCSE, A-Level, BTEC and 11+. Book a taster session.",
};

export default function HomePage() {
  return (
    <>
      <HeroSection />
      <IntroSection />
      <AboutSection />
      <ServicesSection />
      <Testimonials />
      <PortalShowcase />
      <TasterSection />
      <SmarterLearning />
    </>
  );
}
